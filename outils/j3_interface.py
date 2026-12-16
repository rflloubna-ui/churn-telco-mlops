"""Commit du README J3, puis lancement de l'interface web (reste ouverte : bouton Stop pour arreter)."""
import os
import subprocess

from _commun import RACINE, SCRIPTS, cmd, commit, env, log

commit("J3 : README (API, tests, Docker, interface)")
cmd("git", "push")
e = env()
e["API_KEY"] = (RACINE / ".env").read_text(encoding="utf-8").split("=", 1)[1].strip()
e["API_URL"] = "http://localhost:8000"
log("Interface web : http://localhost:8501 (bouton Stop de VS Code pour l'arreter)")
subprocess.run([str(SCRIPTS / "streamlit.exe"), "run", "web/app.py", "--server.headless", "true",
                "--browser.gatherUsageStats", "false"], cwd=RACINE, env=e)
