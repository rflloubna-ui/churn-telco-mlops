"""Etape DVC 'evaluer' : mesure finale sur le jeu de test, equite, promotion 'champion'.

Le test n'a servi ni a choisir le modele ni a choisir le seuil.
Si les criteres du README sont remplis, la version 'challenger' devient 'champion'.
L'ancien champion garde l'alias 'precedent' pour pouvoir revenir en arriere (rollback).
"""
import json

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd
from mlflow import MlflowClient
from sklearn.metrics import average_precision_score, f1_score, precision_score, recall_score, roc_auc_score

from commun import RACINE, lire_params
from metier import CIBLE, VARIABLES, decider, gain_aleatoire, gain_campagne, meilleur_seuil, valeur_client

p = lire_params()
c, crit, nom = p["campagne"], p["criteres"], p["entrainement"]["modele_registre"]
fiche = json.loads((RACINE / "models/modele.json").read_text(encoding="utf-8"))
modele = joblib.load(RACINE / "models/modele.joblib")
test = pd.read_csv(RACINE / "data/processed/test.csv", dtype={"SeniorCitizen": str})
y = test[CIBLE].to_numpy()
proba = modele.predict_proba(test[VARIABLES])[:, 1]
valeur = valeur_client(test, c)
seuil = fiche["seuil"]
cible_sans_correction = proba >= seuil
cible = decider(proba, test[fiche["groupe_equite"]], fiche["seuils_groupe"])

gain = gain_campagne(y, cible, valeur, c)
alea = gain_aleatoire(y, int(cible.sum()), valeur, c)
tous = gain_campagne(y, np.ones_like(cible), valeur, c)

# Equite : rappel (part des vrais partants reperes) par groupe
equite = {}
for col in ["SeniorCitizen", "gender"]:
    rappels = {str(g): float(recall_score(y[test[col] == g], cible[test[col] == g])) for g in sorted(test[col].unique())}
    equite[col] = {"rappel_par_groupe": rappels, "ecart": max(rappels.values()) - min(rappels.values())}
g = test[fiche["groupe_equite"]].astype(str)
r0 = [recall_score(y[g == v], cible_sans_correction[g == v]) for v in sorted(g.unique())]
equite["sans_correction"] = {"gain": gain_campagne(y, cible_sans_correction, valeur, c),
                             "ecart": float(max(r0) - min(r0))}

m = {
    "modele": fiche["run"], "version_registre": fiche["version_registre"], "seuil": seuil,
    "seuils_groupe": fiche["seuils_groupe"],
    "auc_pr": average_precision_score(y, proba), "roc_auc": roc_auc_score(y, proba),
    "f1": f1_score(y, cible), "precision": precision_score(y, cible), "rappel": recall_score(y, cible),
    "clients_cibles": int(cible.sum()), "clients_test": int(len(y)),
    "gain_campagne": gain, "gain_ciblage_aleatoire": alea, "gain_tout_le_monde": tous,
    "equite": equite,
}
criteres = {
    "auc_pr_suffisante": m["auc_pr"] >= crit["auc_pr_min"],
    "gain_positif": gain > 0,
    "mieux_que_le_hasard": gain > alea,
    "ecart_rappel_senior_ok": equite["SeniorCitizen"]["ecart"] <= crit["ecart_rappel_max"],
}
m["criteres"] = criteres
m["valide"] = all(criteres.values())

print(f"Modele {m['modele']} (registre v{m['version_registre']}), seuils {fiche['seuils_groupe']}")
print(f"AUC-PR {m['auc_pr']:.3f} | ROC-AUC {m['roc_auc']:.3f} | F1 {m['f1']:.3f} | "
      f"precision {m['precision']:.3f} | rappel {m['rappel']:.3f}")
print(f"Clients cibles : {m['clients_cibles']} / {m['clients_test']}")
print(f"Gain net campagne : {gain:,.0f}  | au hasard (meme nombre) : {alea:,.0f}  | tout le monde : {tous:,.0f}")
sc = equite["sans_correction"]
print(f"Sans correction d'equite (seuil unique {seuil:.2f}) : gain {sc['gain']:,.0f}, ecart senior {sc['ecart']:.1%}")
for col, e in [(k, v) for k, v in equite.items() if k != "sans_correction"]:
    print(f"Rappel par {col} : " + " ; ".join(f"{g} {r:.1%}" for g, r in e["rappel_par_groupe"].items())
          + f"  (ecart {e['ecart']:.1%})")
for k, v in criteres.items():
    print(f"  [{'OK' if v else 'NON'}] {k}")

# Courbe : gain selon le seuil
_, _, seuils, gains = meilleur_seuil(y, proba, valeur, c)
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(seuils, gains, color="black")
ax.axvline(seuil, color="grey", linestyle="--", label=f"seuil unique (validation) = {seuil:.2f}")
ax.axhline(gain, color="grey", linestyle=":", label=f"gain avec seuils par groupe = {gain:,.0f}")
ax.axhline(0, color="grey", linewidth=0.8)
ax.set_xlabel("seuil de probabilite")
ax.set_ylabel("gain net de la campagne (jeu de test)")
ax.set_title("Gain de la campagne selon le seuil de ciblage")
ax.legend()
fig.tight_layout()
fig.savefig(RACINE / "reports/courbe_gain.png", dpi=120)

# Registre : promotion si les criteres sont remplis
mlflow.set_tracking_uri("sqlite:///mlflow.db")
client = MlflowClient()
version = str(fiche["version_registre"])
client.set_model_version_tag(nom, version, "valide_test", str(m["valide"]))
if m["valide"]:
    try:
        ancien = client.get_model_version_by_alias(nom, "champion").version
    except Exception:
        ancien = None
    if ancien and ancien != version:
        client.set_registered_model_alias(nom, "precedent", ancien)
    client.set_registered_model_alias(nom, "champion", version)
    print(f"Registre : version {version} promue 'champion'" + (f" (ancienne : v{ancien} -> 'precedent')" if ancien else ""))
else:
    print("Registre : criteres non remplis, le champion actuel est conserve")

arrondi = lambda v: round(v, 4) if isinstance(v, float) else v
m_plat = {k: arrondi(v) for k, v in m.items() if not isinstance(v, dict)}
m_plat["ecart_rappel_senior"] = round(equite["SeniorCitizen"]["ecart"], 4)
m_plat["gain_sans_correction"] = round(equite["sans_correction"]["gain"], 2)
m_plat["ecart_rappel_senior_sans_correction"] = round(equite["sans_correction"]["ecart"], 4)
m_plat["ecart_rappel_genre"] = round(equite["gender"]["ecart"], 4)
(RACINE / "reports/metrics.json").write_text(json.dumps(m_plat, indent=2), encoding="utf-8")
(RACINE / "reports/evaluation.json").write_text(json.dumps(m, indent=2, default=arrondi), encoding="utf-8")
