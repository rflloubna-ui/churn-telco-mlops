"""Lanceur : execute avec le Python du .venv le script d'outils/ nomme dans outils/etape.txt."""
import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
nom = (RACINE / "outils" / "etape.txt").read_text(encoding="utf-8").strip()
python = RACINE / ".venv" / "Scripts" / "python.exe"
print(f"Lancement de outils/{nom} avec {python}", flush=True)
sys.exit(subprocess.call([str(python), str(RACINE / "outils" / nom)], cwd=RACINE))
