"""Retour en arriere (rollback) du modele en production dans le registre MLflow (jalon J4).

    python monitoring/rollback.py              # revient a la version marquee 'precedent'
    python monitoring/rollback.py --version 1  # revient a une version precise
    python monitoring/rollback.py --etat       # affiche les alias sans rien changer

Le batch mensuel (src/cibler.py) charge toujours 'models:/churn-telco@champion' : deplacer l'alias suffit,
sans reentrainer ni redeployer. Pour l'API, relancer l'image Docker taguee avec l'ancienne version.
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

import mlflow
from mlflow import MlflowClient

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from commun import lire_params  # noqa: E402

nom = lire_params()["entrainement"]["modele_registre"]
mlflow.set_tracking_uri("sqlite:///mlflow.db")  # lancer depuis la racine du projet
client = MlflowClient()


def alias(a):
    try:
        return client.get_model_version_by_alias(nom, a).version
    except Exception:
        return None


def etat():
    for v in sorted(client.search_model_versions(f"name='{nom}'"), key=lambda v: int(v.version)):
        v = client.get_model_version(nom, v.version)  # la recherche ne renvoie pas les alias
        print(f"  v{v.version}  alias={v.aliases or '-'}  valide_test={v.tags.get('valide_test', '?')}  "
              f"run={v.tags.get('run', '?')}")


ap = argparse.ArgumentParser()
ap.add_argument("--version", type=str)
ap.add_argument("--etat", action="store_true")
args = ap.parse_args()

print(f"Registre {nom} - avant :")
etat()
if args.etat:
    sys.exit(0)

actuel = alias("champion")
cible = args.version or alias("precedent")
if cible is None:
    sys.exit("Rien a faire : aucune version 'precedent' (une seule version a ete en production).")
if cible == actuel:
    sys.exit(f"La version {cible} est deja 'champion'.")
client.get_model_version(nom, cible)  # erreur claire si la version n'existe pas

client.set_registered_model_alias(nom, "champion", cible)
if actuel:
    client.set_registered_model_alias(nom, "precedent", actuel)
    client.set_model_version_tag(nom, actuel, "retire_le", datetime.now().isoformat(timespec="seconds"))
client.set_model_version_tag(nom, cible, "rollback_le", datetime.now().isoformat(timespec="seconds"))
print(f"\nRollback : champion v{actuel} -> v{cible} (v{actuel} garde l'alias 'precedent' pour annuler)")
print(f"Registre {nom} - apres :")
etat()
