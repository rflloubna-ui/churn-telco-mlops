"""Fonctions partagees par les scripts d'outils/ (journal, commandes, commit)."""
import datetime
import os
import subprocess
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
JOURNAL = RACINE / "outils" / "_journal.txt"
SCRIPTS = RACINE / ".venv" / "Scripts"
TRAILER = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def log(msg):
    ligne = f"{datetime.datetime.now():%H:%M:%S} {msg}"
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(ligne + "\n")
    # la console Windows (cp1252) ne sait pas afficher certains caracteres de DVC
    print(ligne.encode("ascii", "replace").decode("ascii"), flush=True)


def env():
    e = dict(os.environ)
    e["PATH"] = str(SCRIPTS) + os.pathsep + e.get("PATH", "")
    e["PYTHONIOENCODING"] = "utf-8"
    e["PYTHONUNBUFFERED"] = "1"
    e["MLFLOW_DISABLE_AGENT_HINT"] = "1"
    return e


def _resoudre(prog):
    """Sous Windows, subprocess ne cherche pas dans le PATH modifie : on prend l'exe du .venv."""
    exe = SCRIPTS / f"{prog}.exe"
    return str(exe) if exe.exists() else prog


def cmd(*args, montrer=True):
    args = [_resoudre(args[0]), *args[1:]]
    try:
        r = subprocess.run(list(args), cwd=RACINE, env=env(), capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except FileNotFoundError:
        log(f"$ {args[0]} : programme introuvable")
        return -1, "introuvable"
    sortie = (r.stdout + r.stderr).strip()
    if montrer:
        log(f"$ {' '.join([Path(args[0]).name, *args[1:]])}  (code {r.returncode})" + (f"\n{sortie}" if sortie else ""))
    return r.returncode, sortie


def py(script, *args):
    return cmd(str(SCRIPTS / "python.exe"), script, *args)


def commit(message):
    cmd("git", "add", "-A")
    return cmd("git", "commit", "-m", f"{message}\n\n{TRAILER}")
