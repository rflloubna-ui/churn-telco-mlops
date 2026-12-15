"""Utilitaires partages : lecture de params.yaml et chemins du projet."""
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]


def lire_params():
    with open(RACINE / "params.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)
