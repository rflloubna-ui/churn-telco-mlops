"""Etape DVC 'expliquer' : explicabilite SHAP du modele retenu (jalon J4).

- global : importance moyenne |SHAP| de chaque variable d'origine (somme des colonnes one-hot)
- local  : decomposition de la prediction pour 3 clients du test (risque fort, moyen, faible)
"""
import json

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap

from commun import RACINE
from metier import CATEGORIELLES, CIBLE, ID, NUMERIQUES, VARIABLES

modele = joblib.load(RACINE / "models/modele.joblib")
prep, estimateur = modele.named_steps["prep"], modele.named_steps["modele"]
test = pd.read_csv(RACINE / "data/processed/test.csv", dtype={"SeniorCitizen": str})
X = test[VARIABLES]
Xt = pd.DataFrame(prep.transform(X), columns=prep.get_feature_names_out())

explicateur = shap.TreeExplainer(estimateur)
valeurs = explicateur(Xt)             # en log-odds (sortie brute du boosting)
sv = valeurs.values if valeurs.values.ndim == 2 else valeurs.values[:, :, 1]


def variable_origine(col):
    nom = col.split("__", 1)[1]
    for v in NUMERIQUES + CATEGORIELLES:
        if nom == v or nom.startswith(v + "_"):
            return v
    return nom


origine = [variable_origine(c) for c in Xt.columns]
contrib = pd.DataFrame(sv, columns=Xt.columns).T.groupby(origine).sum().T   # par variable d'origine
importance = contrib.abs().mean().sort_values(ascending=False)

fig, ax = plt.subplots(figsize=(7, 5))
importance.head(12)[::-1].plot.barh(ax=ax, color="dimgray")
ax.set_xlabel("importance moyenne |SHAP| (log-odds)")
ax.set_title("Variables qui pesent le plus sur le risque de depart")
fig.tight_layout()
fig.savefig(RACINE / "reports/shap_global.png", dpi=120)
plt.close(fig)

# sens de l'effet : correlation entre valeur (numerique) et contribution
lignes = ["| Rang | Variable | Importance | Lecture |", "|---|---|---|---|"]
for i, (v, imp) in enumerate(importance.head(10).items(), 1):
    if v in NUMERIQUES:
        r = np.corrcoef(X[v].astype(float), contrib[v])[0, 1]
        lecture = f"plus {v} est eleve, plus le risque {'monte' if r > 0 else 'baisse'}"
    else:
        moy = contrib[v].groupby(X[v].values).mean().sort_values()
        lecture = f"risque le plus haut : {moy.index[-1]} ; le plus bas : {moy.index[0]}"
    lignes.append(f"| {i} | {v} | {imp:.3f} | {lecture} |")

# local : 3 clients
proba = modele.predict_proba(X)[:, 1]
choix = {"fort": int(np.argmax(proba)), "moyen": int(np.argmin(np.abs(proba - 0.35))), "faible": int(np.argmin(proba))}
base = float(np.ravel(explicateur.expected_value)[-1])
locales = {}
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (niveau, i) in zip(axes, choix.items()):
    c = contrib.iloc[i].sort_values(key=np.abs, ascending=False).head(8)
    ax.barh([f"{v} = {X.iloc[i][v]}" for v in c.index][::-1], c.values[::-1],
            color=["firebrick" if x > 0 else "seagreen" for x in c.values[::-1]])
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_title(f"Client {test.iloc[i][ID]} : risque {proba[i]:.0%}")
    ax.set_xlabel("contribution (rouge = augmente le risque)")
    locales[niveau] = {"client": test.iloc[i][ID], "probabilite": round(float(proba[i]), 4),
                       "parti_reellement": bool(test.iloc[i][CIBLE]),
                       "contributions": {v: round(float(x), 3) for v, x in c.items()}}
fig.suptitle("Explication locale : pourquoi ce score ?")
fig.tight_layout()
fig.savefig(RACINE / "reports/shap_local.png", dpi=110)

texte = ["# Explicabilite SHAP (jeu de test)", "", f"Modele : gradient boosting, {len(X)} clients.",
         f"Valeur de base (log-odds moyen) : {base:.3f}", "", "## Importance globale", "", *lignes, "",
         "## Explications locales", ""]
for niveau, d in locales.items():
    texte.append(f"- **Risque {niveau}** - client {d['client']}, probabilite {d['probabilite']:.0%} "
                 f"(parti en realite : {'oui' if d['parti_reellement'] else 'non'}) : "
                 + ", ".join(f"{v} {x:+.2f}" for v, x in list(d["contributions"].items())[:4]))
(RACINE / "reports/explicabilite.md").write_text("\n".join(texte) + "\n", encoding="utf-8")
json.dump({"importance": importance.round(4).to_dict(), "locales": locales},
          open(RACINE / "reports/shap.json", "w", encoding="utf-8"), indent=2)
print("\n".join(texte))
