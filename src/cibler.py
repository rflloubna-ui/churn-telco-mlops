"""Etape DVC 'cibler' : batch mensuel. Produit le fichier des clients a contacter.

Le modele est charge depuis le registre MLflow (alias 'champion'), pas depuis un fichier :
c'est la version validee qui sert en production.
"""
import json

import mlflow
import pandas as pd

from commun import RACINE, lire_params
from metier import ID, VARIABLES, decider, nettoyer, valeur_client

p = lire_params()
c, pc, nom = p["campagne"], p["ciblage"], p["entrainement"]["modele_registre"]
mlflow.set_tracking_uri("sqlite:///mlflow.db")
client = mlflow.MlflowClient()
try:
    version = client.get_model_version_by_alias(nom, "champion")
except Exception:
    raise SystemExit("Aucun modele 'champion' dans le registre : lancer d'abord l'etape evaluer.")
regle = mlflow.artifacts.load_dict(f"runs:/{version.run_id}/seuils.json")

uri = f"models:/{nom}@champion"
modele = mlflow.sklearn.load_model(uri)  # les types de confiance sont notes dans le modele

clients = pd.read_csv(RACINE / pc["clients_du_mois"], dtype={"SeniorCitizen": str})
clients = nettoyer(clients.drop(columns=["Churn"], errors="ignore"))
proba = modele.predict_proba(clients[VARIABLES])[:, 1]
valeur = valeur_client(clients, c)

sortie = pd.DataFrame({
    ID: clients[ID],
    "probabilite_depart": proba.round(4),
    "valeur_12_mois": valeur.round(2),
    "gain_attendu_offre": (proba * c["taux_succes"] * valeur - c["cout_offre"]).round(2),
    "contrat": clients["Contract"],
    "a_contacter": decider(proba, clients[regle["groupe"]], regle["seuils"]),
}).sort_values("gain_attendu_offre", ascending=False)
sortie.insert(0, "rang", range(1, len(sortie) + 1))
sortie.to_csv(RACINE / "reports/ciblage.csv", index=False)

n = int(sortie["a_contacter"].sum())
resume = {"mois": pc["mois"], "modele_version": int(version.version), "seuils": regle["seuils"],
          "clients_analyses": len(sortie), "clients_a_contacter": n,
          "cout_campagne": n * c["cout_offre"],
          "gain_attendu": round(float(sortie.loc[sortie.a_contacter, "gain_attendu_offre"].sum()), 2)}
(RACINE / "reports/ciblage_resume.json").write_text(json.dumps(resume, indent=2), encoding="utf-8")
print(f"Ciblage {pc['mois']} : modele v{version.version} (champion), seuils {regle['seuils']}")
print(f"{n} clients a contacter sur {len(sortie)} | cout {resume['cout_campagne']:,} | gain attendu {resume['gain_attendu']:,.0f}")
print("-> reports/ciblage.csv")
