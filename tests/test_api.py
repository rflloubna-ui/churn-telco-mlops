"""Tests de l'API (jalon J3) : lancer avec  python -m pytest -v"""
import json
import os
import time
from pathlib import Path

import numpy as np
import pytest

os.environ.setdefault("API_KEY", "cle-de-test")
from fastapi.testclient import TestClient  # noqa: E402

from api.main import app  # noqa: E402

RACINE = Path(__file__).resolve().parents[1]
CLE = {"X-API-Key": os.environ["API_KEY"]}
client = TestClient(app)

CLIENT_RISQUE = {  # mois par mois, fibre, cheque electronique, 1 mois d'anciennete
    "customerID": "TEST-1", "gender": "Female", "SeniorCitizen": "No", "Partner": "No",
    "Dependents": "No", "tenure": 1, "PhoneService": "Yes", "MultipleLines": "No",
    "InternetService": "Fiber optic", "OnlineSecurity": "No", "OnlineBackup": "No",
    "DeviceProtection": "No", "TechSupport": "No", "StreamingTV": "Yes", "StreamingMovies": "Yes",
    "Contract": "Month-to-month", "PaperlessBilling": "Yes", "PaymentMethod": "Electronic check",
    "MonthlyCharges": 95.0,
}
CLIENT_FIDELE = {**CLIENT_RISQUE, "customerID": "TEST-2", "tenure": 70, "Contract": "Two year",
                 "PaymentMethod": "Credit card (automatic)", "InternetService": "DSL",
                 "OnlineSecurity": "Yes", "TechSupport": "Yes", "Partner": "Yes", "MonthlyCharges": 60.0}


def test_sante_sans_cle():
    r = client.get("/sante")
    assert r.status_code == 200
    assert r.json()["statut"] == "ok" and "churn-telco" in r.json()["version_modele"]


@pytest.mark.parametrize("entetes", [{}, {"X-API-Key": "mauvaise"}])
def test_cle_obligatoire(entetes):
    assert client.post("/predire", json=CLIENT_RISQUE, headers=entetes).status_code == 401


def test_prediction_valide():
    r = client.post("/predire", json=CLIENT_RISQUE, headers=CLE)
    assert r.status_code == 200
    p = r.json()
    assert 0 <= p["probabilite_depart"] <= 1
    assert p["customerID"] == "TEST-1" and "X-Latence-ms" in r.headers


def test_le_modele_classe_dans_le_bon_sens():
    risque = client.post("/predire", json=CLIENT_RISQUE, headers=CLE).json()
    fidele = client.post("/predire", json=CLIENT_FIDELE, headers=CLE).json()
    assert risque["probabilite_depart"] > fidele["probabilite_depart"]
    assert risque["a_contacter"] and not fidele["a_contacter"]


@pytest.mark.parametrize("modif", [
    {"Contract": "Three year"},            # valeur inconnue
    {"tenure": -3},                        # hors bornes
    {"MonthlyCharges": "beaucoup"},        # mauvais type
    {"InternetService": "No"},             # incoherent avec les services internet
    {"couleur": "bleu"},                   # champ en trop
])
def test_entrees_invalides_refusees(modif):
    assert client.post("/predire", json={**CLIENT_RISQUE, **modif}, headers=CLE).status_code == 422


def test_champ_manquant():
    incomplet = {k: v for k, v in CLIENT_RISQUE.items() if k != "gender"}
    assert client.post("/predire", json=incomplet, headers=CLE).status_code == 422


def test_lot():
    r = client.post("/predire_lot", json={"clients": [CLIENT_RISQUE, CLIENT_FIDELE]}, headers=CLE)
    assert r.status_code == 200 and len(r.json()) == 2
    assert client.post("/predire_lot", json={"clients": []}, headers=CLE).status_code == 422


def test_latence():
    """200 appels : on note p50 / p95 dans reports/latence.json ; exigence p95 < 100 ms."""
    mesures = []
    for _ in range(200):
        debut = time.perf_counter()
        assert client.post("/predire", json=CLIENT_RISQUE, headers=CLE).status_code == 200
        mesures.append((time.perf_counter() - debut) * 1000)
    res = {"appels": 200, "p50_ms": round(float(np.percentile(mesures, 50)), 2),
           "p95_ms": round(float(np.percentile(mesures, 95)), 2), "max_ms": round(max(mesures), 2)}
    (RACINE / "reports").mkdir(exist_ok=True)
    (RACINE / "reports/latence.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(res)
    assert res["p95_ms"] < 100
    m = client.get("/metriques", headers=CLE).json()
    assert m["appels"] >= 200
