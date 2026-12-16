import shutil

from _commun import RACINE, cmd, commit, log

log("=== J4 : debut ===")
code, _ = cmd("dvc", "repro")
if code != 0:
    log("ERREUR : dvc repro a echoue")
    raise SystemExit(1)
cmd("dvc", "push")
cmd("dvc", "status")
# images pour le README GitHub (les PNG de reports/ sont geres par DVC)
(RACINE / "docs/images").mkdir(parents=True, exist_ok=True)
for nom in ["shap_global.png", "shap_local.png", "courbe_gain.png"]:
    shutil.copy(RACINE / "reports" / nom, RACINE / "docs/images" / nom)
log("Images copiees dans docs/images")
cmd("python", "monitoring/rollback.py", "--etat")
cmd("python", "monitoring/rollback.py")      # doit dire : rien a faire (une seule version)
cmd("docker", "tag", "churn-telco-api:1.0", "churn-telco-api:v1")
cmd("docker", "images", "churn-telco-api", "--format", "{{.Repository}}:{{.Tag}}  {{.Size}}")
cmd("python", "outils/readme_j4.py")
cmd("git", "status", "--short")
commit("J4 : SHAP, surveillance de derive (PSI), rollback, fiche modele, procedure, architecture")
cmd("git", "push")
cmd("git", "log", "--oneline")
log("=== J4 : fin ===")
