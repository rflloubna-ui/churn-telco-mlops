"""Etape DVC 'entrainer' : 16 essais suivis dans MLflow, choix du meilleur sur la validation.

- reference simple : regression logistique (8 reglages)
- modeles classiques : foret aleatoire (4), gradient boosting (3)
- AutoML : FLAML (1 essai, budget de temps fixe)
Le meilleur essai (gain de campagne sur la validation) est enregistre dans le registre
MLflow avec l'alias 'challenger'. L'etape 'evaluer' le promeut 'champion' s'il passe les criteres.
"""
import json
import time
import warnings

import joblib
import mlflow
import numpy as np
import pandas as pd
import skops.io as sio
from flaml import AutoML
from mlflow import MlflowClient
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from commun import RACINE, lire_params
from metier import CATEGORIELLES, CIBLE, NUMERIQUES, VARIABLES, meilleur_seuil, seuils_equitables, valeur_client

warnings.filterwarnings("ignore")
p = lire_params()
pe, c, graine = p["entrainement"], p["campagne"], p["preparation"]["graine"]

train = pd.read_csv(RACINE / "data/processed/train.csv", dtype={"SeniorCitizen": str})
val = pd.read_csv(RACINE / "data/processed/val.csv", dtype={"SeniorCitizen": str})
Xtr, ytr = train[VARIABLES], train[CIBLE]
Xva, yva = val[VARIABLES], val[CIBLE]
valeur_va = valeur_client(val, c)


def preparation():
    return ColumnTransformer([
        ("num", StandardScaler(), NUMERIQUES),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORIELLES),
    ])


def essais():
    for C in pe["logreg_C"]:
        for cw in pe["logreg_class_weight"]:
            cw = None if cw == "none" else cw
            yield "reference_logreg", {"C": C, "class_weight": str(cw)}, \
                LogisticRegression(C=C, class_weight=cw, max_iter=2000)
    for n, prof in pe["foret"]:
        yield "foret_aleatoire", {"n_estimators": n, "max_depth": str(prof)}, \
            RandomForestClassifier(n_estimators=n, max_depth=prof, min_samples_leaf=5,
                                   n_jobs=-1, random_state=graine)
    for lr, prof in pe["boosting"]:
        yield "gradient_boosting", {"learning_rate": lr, "max_depth": prof}, \
            HistGradientBoostingClassifier(learning_rate=lr, max_depth=prof, random_state=graine)
    yield "automl_flaml", {"time_budget_s": pe["automl_budget_s"], "metric": "ap"}, \
        AutoML(task="classification", metric="ap", time_budget=pe["automl_budget_s"],
               estimator_list=["lgbm", "xgboost", "rf", "extra_tree"],
               seed=graine, verbose=0, mlflow_logging=False)


def types_de_confiance(modele):
    """Types que skops refuse par defaut. Ce sont nos propres modeles, entraines ici : on les accepte."""
    return sio.get_untrusted_types(data=sio.dumps(modele))


mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment(pe["experience"])
resultats = []
for famille, reglages, estimateur in essais():
    modele = Pipeline([("prep", preparation()), ("modele", estimateur)])
    with mlflow.start_run(run_name=f"{famille}-{len(resultats) + 1:02d}") as run:
        debut = time.perf_counter()
        modele.fit(Xtr, ytr)
        duree = time.perf_counter() - debut
        if famille == "automl_flaml":
            # On garde le modele final trouve par FLAML (memes probabilites, sauvegardable par MLflow)
            modele = Pipeline([("prep", modele.named_steps["prep"]), ("modele", estimateur.model.estimator)])
        proba = modele.predict_proba(Xva)[:, 1]
        seuil, gain, _, _ = meilleur_seuil(yva, proba, valeur_va, c)
        decision = proba >= seuil
        m = {
            "val_auc_pr": average_precision_score(yva, proba),
            "val_roc_auc": roc_auc_score(yva, proba),
            "val_f1": f1_score(yva, decision),
            "val_rappel": recall_score(yva, decision),
            "val_gain": gain,
            "seuil": seuil,
            "duree_entrainement_s": duree,
        }
        if famille == "automl_flaml":
            reglages["meilleur_algo"] = estimateur.best_estimator
            reglages.update({f"automl_{k}": v for k, v in estimateur.best_config.items()})
        mlflow.set_tags({"famille": famille, "jalon": "J2"})
        mlflow.log_params({"famille": famille, **reglages})
        mlflow.log_metrics(m)
        info = mlflow.sklearn.log_model(modele, name="modele", input_example=Xva.head(3),
                                        skops_trusted_types=types_de_confiance(modele))
        resultats.append({"run": run.info.run_name, "run_id": run.info.run_id, "famille": famille,
                          "uri": info.model_uri, "modele": modele, **m})
        print(f"{run.info.run_name:22s} AUC-PR {m['val_auc_pr']:.3f}  F1 {m['val_f1']:.3f}  "
              f"seuil {seuil:.2f}  gain {gain:9.0f}  ({duree:.1f} s)")

meilleur = max(resultats, key=lambda r: r["val_gain"])
print(f"\nMeilleur essai : {meilleur['run']} (gain validation {meilleur['val_gain']:.0f})")

# Correction d'equite : un seuil par groupe, choisi sur la validation
pq = p["equite"]
groupe_va = val[pq["groupe"]].astype(str)
if pq["correction"]:
    proba_va = meilleur["modele"].predict_proba(Xva)[:, 1]
    res = seuils_equitables(yva, proba_va, valeur_va, groupe_va, c, p["criteres"]["ecart_rappel_max"] - pq["marge"])
    if res is None:
        raise SystemExit("Aucun couple de seuils ne respecte la contrainte d'equite")
    gain_eq, seuils_groupe, ecart_eq = res
    print(f"Seuils equitables ({pq['groupe']}) : {seuils_groupe} | gain validation {gain_eq:.0f} "
          f"(sans correction {meilleur['val_gain']:.0f}) | ecart de rappel {ecart_eq:.1%}")
else:
    seuils_groupe = {g: meilleur["seuil"] for g in sorted(groupe_va.unique())}
with mlflow.start_run(run_id=meilleur["run_id"]):
    mlflow.log_dict({"groupe": pq["groupe"], "seuils": seuils_groupe}, "seuils.json")
    mlflow.log_metrics({f"seuil_{pq['groupe']}_{g}": s for g, s in seuils_groupe.items()})

# Registre : nouvelle version + alias 'challenger'
version = mlflow.register_model(meilleur["uri"], pe["modele_registre"])
client = MlflowClient()
client.set_registered_model_alias(pe["modele_registre"], "challenger", version.version)
client.set_model_version_tag(pe["modele_registre"], version.version, "run", meilleur["run"])
print(f"Registre : {pe['modele_registre']} version {version.version} -> alias 'challenger'")

(RACINE / "models").mkdir(exist_ok=True)
joblib.dump(meilleur["modele"], RACINE / "models/modele.joblib")
fiche = {"run": meilleur["run"], "run_id": meilleur["run_id"], "famille": meilleur["famille"],
         "version_registre": int(version.version), "seuil": meilleur["seuil"],
         "groupe_equite": pq["groupe"], "seuils_groupe": seuils_groupe}
(RACINE / "models/modele.json").write_text(json.dumps(fiche, indent=2), encoding="utf-8")

# Tableau de comparaison (meilleur essai de chaque famille)
tab = pd.DataFrame([{k: v for k, v in r.items() if k not in ("modele", "uri", "run_id")} for r in resultats])
(RACINE / "reports").mkdir(exist_ok=True)
tab.round(4).to_csv(RACINE / "reports/essais.csv", index=False)
par_famille = tab.sort_values("val_gain", ascending=False).groupby("famille", sort=False).head(1)
lignes = ["| Famille | Meilleur essai | AUC-PR | F1 | Seuil | Gain validation | Durée (s) |",
          "|---|---|---|---|---|---|---|"]
for _, r in par_famille.iterrows():
    lignes.append(f"| {r.famille} | {r.run} | {r.val_auc_pr:.3f} | {r.val_f1:.3f} | {r.seuil:.2f} | "
                  f"{r.val_gain:,.0f} | {r.duree_entrainement_s:.1f} |")
(RACINE / "reports/comparaison.md").write_text(
    f"# Comparaison des modeles (validation, {len(val)} clients)\n\n{len(resultats)} essais au total.\n\n"
    + "\n".join(lignes) + "\n", encoding="utf-8")
json.dump({k: round(v, 4) for k, v in meilleur.items() if k.startswith("val_") or k == "seuil"},
          open(RACINE / "reports/validation.json", "w"), indent=2)
