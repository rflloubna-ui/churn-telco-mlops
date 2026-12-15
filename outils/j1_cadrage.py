"""Jalon J1 : donnees telechargees et verifiees, versionnees avec DVC, exploration, commit."""
from _commun import cmd, commit, log, py

log("=== J1 cadrage : debut ===")
py("src/telecharger.py")
if cmd("dvc", "version", montrer=False)[0] != 0:
    log("ERREUR : dvc introuvable dans le .venv")
cmd("dvc", "init")
cmd("dvc", "add", "data/raw/telco.csv")
cmd("dvc", "remote", "add", "-d", "-f", "stockage", "../dvc-stockage-churn")
cmd("dvc", "push")
py("src/explorer.py")
cmd("git", "status", "--short")
commit("J1 : donnees Telco versionnees avec DVC, exploration, cadrage")
cmd("git", "log", "--oneline", "-5")
log("=== J1 cadrage : fin ===")
