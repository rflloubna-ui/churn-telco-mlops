"""Etape 0 : verifie les outils, cree le .venv, installe les dependances, fige requirements.txt,
initialise Git. Toute la sortie est aussi ecrite dans outils/_journal.txt."""
import datetime
import shutil
import subprocess
import sys
from importlib import metadata
from pathlib import Path

PROJET = Path(__file__).resolve().parents[1]
JOURNAL = PROJET / "outils" / "_journal.txt"
VENV_PY = PROJET / ".venv" / "Scripts" / "python.exe"
PY313 = Path(r"C:\Python\Python313\python.exe")

# Dependances directes du projet (toutes les etapes J1 a J4)
PAQUETS = ["pandas", "scikit-learn", "mlflow==3.16.1", "dvc", "pyyaml", "matplotlib", "joblib",
           "flaml[automl]", "shap", "fastapi", "uvicorn", "httpx", "pytest", "streamlit", "requests"]


def log(msg):
    ligne = f"{datetime.datetime.now():%H:%M:%S} {msg}"
    print(ligne, flush=True)
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(ligne + "\n")


def lancer(cmd, **kw):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=PROJET, **kw)
        return r.returncode, (r.stdout + r.stderr).strip()
    except FileNotFoundError:
        return -1, "introuvable"


log("=== Etape 0 : debut ===")
# 1. Outils installes
for nom, cmd in [("python", [str(PY313) if PY313.exists() else sys.executable, "--version"]),
                 ("git", ["git", "--version"]), ("docker", ["docker", "--version"]),
                 ("docker engine", ["docker", "info", "--format", "{{.ServerVersion}}"]),
                 ("gh (GitHub CLI)", ["gh", "--version"])]:
    code, out = lancer(cmd)
    log(f"OUTIL {nom:<16}: {'OK ' + out.splitlines()[0] if code == 0 and out else 'ABSENT ou arrete (' + out.splitlines()[0][:80] + ')' if out else 'ABSENT'}")
code, out = lancer(["git", "config", "--global", "user.name"]); log(f"GIT user.name : {out or '(non configure)'}")
code, out = lancer(["git", "config", "--global", "user.email"]); log(f"GIT user.email: {out or '(non configure)'}")

# 2. Environnement virtuel
base = str(PY313) if PY313.exists() else sys.executable
if not VENV_PY.exists():
    log(f"Creation du .venv avec {base}")
    subprocess.check_call([base, "-m", "venv", str(PROJET / ".venv")])
subprocess.call([str(VENV_PY), "-m", "pip", "install", "-q", "--upgrade", "pip"])
log("Installation des dependances (plusieurs minutes)...")
code = subprocess.call([str(VENV_PY), "-m", "pip", "install", *PAQUETS])
log(f"pip install : code {code}")

# 3. requirements.txt fige (versions exactes des dependances directes)
code, out = lancer([str(VENV_PY), "-c",
                    "import importlib.metadata as m,sys\n"
                    "for p in sys.argv[1:]:\n"
                    "  n=p.split('==')[0].split('[')[0]\n"
                    "  print(f'{p.split(\"==\")[0]}=={m.version(n)}')", *PAQUETS])
if code == 0:
    (PROJET / "requirements.txt").write_text(out + "\n", encoding="utf-8")
    log("requirements.txt ecrit :\n" + out)
else:
    log("ERREUR requirements : " + out)

# 4. Git
if not (PROJET / ".git").exists():
    code, out = lancer(["git", "init", "-b", "main"]); log(f"git init : {out}")

# 5. Premier commit (seulement s'il n'y en a pas encore)
code, _ = lancer(["git", "rev-parse", "HEAD"])
if code != 0:
    lancer(["git", "add", "."])
    code, out = lancer(["git", "status", "--short"]); log("Fichiers suivis :\n" + out)
    msg = ("Etape 0 : arborescence, environnement fige, README\n\n"
           "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>")
    code, out = lancer(["git", "commit", "-m", msg]); log(f"git commit (code {code}) : {out}")
code, out = lancer(["git", "log", "--oneline", "-3"]); log("git log :\n" + out)
log("=== Etape 0 : fin ===")
