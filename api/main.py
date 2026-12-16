"""API de prediction de l'attrition (jalon J3).

- GET  /sante       : etat du service et version du modele (sans cle)
- POST /predire     : un client -> probabilite de depart, decision, gain attendu (cle API)
- POST /predire_lot : plusieurs clients (max 1000) (cle API)
- GET  /metriques   : nombre d'appels et latence (p50, p95) depuis le demarrage (cle API)

La cle est lue dans la variable d'environnement API_KEY et envoyee dans l'en-tete X-API-Key.
"""
import json
import os
import secrets
import sys
import time
from pathlib import Path
from typing import Literal, Optional

import joblib
import numpy as np
import pandas as pd
import yaml
from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict, Field, model_validator

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "src"))
from metier import VARIABLES, decider, valeur_client  # noqa: E402

DOSSIER_MODELE = Path(os.environ.get("MODELE_DIR", RACINE / "models"))
CLE_API = os.environ.get("API_KEY")
if not CLE_API:
    raise RuntimeError("Variable d'environnement API_KEY manquante : le service refuse de demarrer sans cle.")

modele = joblib.load(DOSSIER_MODELE / "modele.joblib")
fiche = json.loads((DOSSIER_MODELE / "modele.json").read_text(encoding="utf-8"))
with open(RACINE / "params.yaml", encoding="utf-8") as f:
    CAMPAGNE = yaml.safe_load(f)["campagne"]
VERSION = f"churn-telco v{fiche['version_registre']} ({fiche['run']})"

OuiNon = Literal["Yes", "No"]
Service = Literal["Yes", "No", "No internet service"]


class Client(BaseModel):
    """Description d'un client. Les valeurs reprennent celles du fichier Telco."""
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {
        "customerID": "7590-VHVEG", "gender": "Female", "SeniorCitizen": "No", "Partner": "Yes",
        "Dependents": "No", "tenure": 1, "PhoneService": "No", "MultipleLines": "No phone service",
        "InternetService": "DSL", "OnlineSecurity": "No", "OnlineBackup": "Yes", "DeviceProtection": "No",
        "TechSupport": "No", "StreamingTV": "No", "StreamingMovies": "No", "Contract": "Month-to-month",
        "PaperlessBilling": "Yes", "PaymentMethod": "Electronic check", "MonthlyCharges": 29.85,
        "TotalCharges": 29.85}})

    customerID: Optional[str] = Field(None, max_length=50)
    gender: Literal["Female", "Male"]
    SeniorCitizen: OuiNon
    Partner: OuiNon
    Dependents: OuiNon
    tenure: int = Field(..., ge=0, le=120, description="anciennete en mois")
    PhoneService: OuiNon
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Service
    OnlineBackup: Service
    DeviceProtection: Service
    TechSupport: Service
    StreamingTV: Service
    StreamingMovies: Service
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: OuiNon
    PaymentMethod: Literal["Bank transfer (automatic)", "Credit card (automatic)",
                           "Electronic check", "Mailed check"]
    MonthlyCharges: float = Field(..., gt=0, le=500)
    TotalCharges: Optional[float] = Field(None, ge=0, le=100000,
                                          description="si absent : tenure x MonthlyCharges")

    @model_validator(mode="after")
    def coherence(self):
        services = ["OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
                    "StreamingTV", "StreamingMovies"]
        sans_internet = self.InternetService == "No"
        for s in services:
            if sans_internet != (getattr(self, s) == "No internet service"):
                raise ValueError(f"{s} doit valoir 'No internet service' si et seulement si InternetService = 'No'")
        if (self.PhoneService == "No") != (self.MultipleLines == "No phone service"):
            raise ValueError("MultipleLines doit valoir 'No phone service' si et seulement si PhoneService = 'No'")
        if self.TotalCharges is None:
            self.TotalCharges = round(self.tenure * self.MonthlyCharges, 2)
        return self


class Prediction(BaseModel):
    customerID: Optional[str]
    probabilite_depart: float
    a_contacter: bool
    gain_attendu_offre: float
    version_modele: str


class Lot(BaseModel):
    clients: list[Client] = Field(..., min_length=1, max_length=1000)


app = FastAPI(title="API attrition telecom", version="1.0",
              description="Prevision du depart des clients et aide au ciblage d'une campagne de retention.")
latences: list[float] = []
en_tete_cle = APIKeyHeader(name="X-API-Key", auto_error=False)


def verifier_cle(cle: Optional[str] = Security(en_tete_cle)):
    if cle is None or not secrets.compare_digest(cle, CLE_API):
        raise HTTPException(status_code=401, detail="Cle API absente ou invalide (en-tete X-API-Key)")


@app.middleware("http")
async def mesurer_latence(request: Request, call_next):
    debut = time.perf_counter()
    reponse = await call_next(request)
    ms = (time.perf_counter() - debut) * 1000
    reponse.headers["X-Latence-ms"] = f"{ms:.2f}"
    if request.url.path.startswith("/predire"):
        latences.append(ms)
        del latences[:-10000]
    return reponse


def predire_df(clients: list[Client]) -> list[Prediction]:
    df = pd.DataFrame([c.model_dump() for c in clients])
    proba = modele.predict_proba(df[VARIABLES])[:, 1]
    cible = decider(proba, df[fiche["groupe_equite"]], fiche["seuils_groupe"])
    valeur = valeur_client(df, CAMPAGNE)
    gain = proba * CAMPAGNE["taux_succes"] * valeur - CAMPAGNE["cout_offre"]
    return [Prediction(customerID=c.customerID, probabilite_depart=round(float(p), 4), a_contacter=bool(a),
                       gain_attendu_offre=round(float(g), 2), version_modele=VERSION)
            for c, p, a, g in zip(clients, proba, cible, gain)]


@app.get("/sante")
def sante():
    return {"statut": "ok", "version_modele": VERSION, "seuils": fiche["seuils_groupe"]}


@app.post("/predire", response_model=Prediction, dependencies=[Depends(verifier_cle)])
def predire(client: Client):
    return predire_df([client])[0]


@app.post("/predire_lot", response_model=list[Prediction], dependencies=[Depends(verifier_cle)])
def predire_lot(lot: Lot):
    return predire_df(lot.clients)


@app.get("/metriques", dependencies=[Depends(verifier_cle)])
def metriques():
    if not latences:
        return {"appels": 0}
    l = np.array(latences)
    return {"appels": len(l), "latence_p50_ms": round(float(np.percentile(l, 50)), 2),
            "latence_p95_ms": round(float(np.percentile(l, 95)), 2), "version_modele": VERSION}
