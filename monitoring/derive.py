"""Etape DVC 'surveiller' : detection de derive des donnees (jalon J4).

Reference = jeu d'entrainement. On compare deux "mois" :
  - mois_normal : le jeu de test (meme distribution) -> aucune alerte attendue
  - mois_derive : le jeu de test modifie (hausse de prix, contrats qui repassent au mois)
    pour verifier que l'alerte se declenche.
Mesure : PSI (Population Stability Index) par variable et sur les probabilites predites ;
plus l'AUC-PR quand les vrais departs du mois sont connus (un mois plus tard en pratique).
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from commun import lire_params  # noqa: E402
from metier import CATEGORIELLES, CIBLE, NUMERIQUES, VARIABLES  # noqa: E402

p = lire_params()
ps = p["surveillance"]
modele = joblib.load(RACINE / "models/modele.joblib")
ref = pd.read_csv(RACINE / "data/processed/train.csv", dtype={"SeniorCitizen": str})
test = pd.read_csv(RACINE / "data/processed/test.csv", dtype={"SeniorCitizen": str})


def psi_numerique(a, b, n=10):
    bornes = np.unique(np.quantile(a, np.linspace(0, 1, n + 1)))
    bornes[0], bornes[-1] = -np.inf, np.inf
    pa = np.histogram(a, bornes)[0] / len(a)
    pb = np.histogram(b, bornes)[0] / len(b)
    return psi(pa, pb)


def psi_categorie(a, b):
    cats = sorted(set(a) | set(b))
    pa = pd.Series(a).value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
    pb = pd.Series(b).value_counts(normalize=True).reindex(cats, fill_value=0).to_numpy()
    return psi(pa, pb)


def psi(pa, pb, eps=1e-4):
    pa, pb = np.clip(pa, eps, None), np.clip(pb, eps, None)
    return float(np.sum((pb - pa) * np.log(pb / pa)))


def niveau(v):
    return "ALERTE" if v > ps["psi_alerte"] else ("attention" if v > ps["psi_attention"] else "stable")


def simuler_derive(df):
    rng = np.random.default_rng(ps["graine"])
    s = ps["simulation"]
    d = df.copy()
    d["MonthlyCharges"] = (d["MonthlyCharges"] * (1 + s["hausse_prix"])).round(2)
    engages = d.index[d["Contract"] != "Month-to-month"]
    bascule = rng.choice(engages, int(len(engages) * s["part_vers_mensuel"]), replace=False)
    d.loc[bascule, "Contract"] = "Month-to-month"
    return d


proba_ref = modele.predict_proba(ref[VARIABLES])[:, 1]
# reference de performance : AUC-PR de validation (celle de l'entrainement est trop optimiste)
auc_ref = json.loads((RACINE / "reports/validation.json").read_text(encoding="utf-8"))["val_auc_pr"]
importantes = []
shap_json = RACINE / "reports/shap.json"
if shap_json.exists():
    importantes = list(json.loads(shap_json.read_text(encoding="utf-8"))["importance"])[:5]

rapport, lignes_md = {}, []
for nom, mois in [("mois_normal", test), ("mois_derive", simuler_derive(test))]:
    psis = {v: psi_numerique(ref[v].to_numpy(float), mois[v].to_numpy(float)) for v in NUMERIQUES}
    psis.update({v: psi_categorie(ref[v].astype(str), mois[v].astype(str)) for v in CATEGORIELLES})
    proba = modele.predict_proba(mois[VARIABLES])[:, 1]
    psi_pred = psi_numerique(proba_ref, proba)
    auc = average_precision_score(mois[CIBLE], proba)
    alertes = [v for v, x in psis.items() if x > ps["psi_alerte"]]
    raisons = []
    if any(v in importantes for v in alertes):
        raisons.append("derive sur une variable importante (SHAP) : " + ", ".join(v for v in alertes if v in importantes))
    if psi_pred > ps["psi_alerte"]:
        raisons.append(f"les scores predits ont change (PSI {psi_pred:.2f})")
    if auc_ref - auc > ps["baisse_auc_pr_max"]:
        raisons.append(f"AUC-PR en baisse ({auc_ref:.3f} -> {auc:.3f})")
    rapport[nom] = {"psi": {k: round(v, 4) for k, v in sorted(psis.items(), key=lambda x: -x[1])},
                    "psi_predictions": round(psi_pred, 4), "part_cible_moyenne": round(float(proba.mean()), 4),
                    "auc_pr": round(float(auc), 4), "variables_en_alerte": alertes,
                    "reentrainement_recommande": bool(raisons), "raisons": raisons}
    lignes_md += [f"## {nom.replace('_', ' ').capitalize()}", "",
                  "| Variable | PSI | Etat |", "|---|---|---|"]
    lignes_md += [f"| {v} | {x:.3f} | {niveau(x)} |" for v, x in list(rapport[nom]["psi"].items())[:8]]
    lignes_md += [f"| *scores predits* | {psi_pred:.3f} | {niveau(psi_pred)} |", "",
                  f"AUC-PR du mois : {auc:.3f} (reference validation {auc_ref:.3f}). "
                  f"Probabilite moyenne : {proba.mean():.1%} (reference {proba_ref.mean():.1%}).", "",
                  "**Decision : " + ("REENTRAINER** - " + " ; ".join(raisons) if raisons else "rien a faire**"), ""]
    print(f"{nom:12s} PSI max {max(psis.values()):.3f} ({max(psis, key=psis.get)}) | PSI scores {psi_pred:.3f} | "
          f"AUC-PR {auc:.3f} | reentrainer : {'OUI - ' + ' ; '.join(raisons) if raisons else 'non'}")

entete = ["# Rapport de derive", "",
          f"Reference : jeu d'entrainement ({len(ref)} clients). Seuils PSI : attention > {ps['psi_attention']}, "
          f"alerte > {ps['psi_alerte']}. Le 'mois derive' est une simulation : facture +"
          f"{ps['simulation']['hausse_prix']:.0%}, {ps['simulation']['part_vers_mensuel']:.0%} des contrats "
          "engages repassent sans engagement.", ""]
(RACINE / "monitoring/rapport_derive.md").write_text("\n".join(entete + lignes_md), encoding="utf-8")
(RACINE / "monitoring/rapport_derive.json").write_text(json.dumps(rapport, indent=2), encoding="utf-8")
