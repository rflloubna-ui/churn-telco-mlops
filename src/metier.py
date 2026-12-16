"""Fonctions communes : variables, preparation des colonnes, gain de la campagne."""
import numpy as np
import pandas as pd

CIBLE = "Churn"
ID = "customerID"
NUMERIQUES = ["tenure", "MonthlyCharges", "TotalCharges"]
CATEGORIELLES = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "PhoneService", "MultipleLines",
    "InternetService", "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
    "StreamingTV", "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
]
VARIABLES = NUMERIQUES + CATEGORIELLES


def nettoyer(df):
    """TotalCharges est un texte avec 11 blancs (clients a 0 mois d'anciennete) : on met 0."""
    df = df.copy()
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"].replace(" ", "0"), errors="coerce").fillna(0.0)
    df["SeniorCitizen"] = df["SeniorCitizen"].map({0: "No", 1: "Yes"}).fillna(df["SeniorCitizen"]).astype(str)
    if CIBLE in df:
        df[CIBLE] = (df[CIBLE] == "Yes").astype(int)
    return df


def valeur_client(df, c):
    """Marge perdue si le client part : facture mensuelle x marge x horizon."""
    return df["MonthlyCharges"].to_numpy() * c["marge"] * c["horizon_mois"]


def gain_campagne(y, cible, valeur, c):
    """Gain net = clients gardes x valeur - offres envoyees x cout."""
    y, cible = np.asarray(y), np.asarray(cible, dtype=bool)
    gardes = (y[cible] == 1) * c["taux_succes"] * valeur[cible]
    return float(gardes.sum() - cible.sum() * c["cout_offre"])


def meilleur_seuil(y, proba, valeur, c):
    """Teste les seuils de 0,05 a 0,95 et garde celui qui maximise le gain."""
    seuils = np.round(np.arange(0.05, 0.951, 0.01), 2)
    gains = [gain_campagne(y, proba >= s, valeur, c) for s in seuils]
    i = int(np.argmax(gains))
    return float(seuils[i]), float(gains[i]), seuils, np.array(gains)


def gain_aleatoire(y, n_cibles, valeur, c):
    """Gain moyen si on choisit le meme nombre de clients au hasard."""
    y = np.asarray(y)
    part = n_cibles / len(y)
    return float(part * (y * c["taux_succes"] * valeur).sum() - n_cibles * c["cout_offre"])


def decider(proba, groupe, seuils):
    """Decision de ciblage avec un seuil par groupe (ex. {'No': 0.22, 'Yes': 0.36})."""
    groupe = np.asarray(groupe).astype(str)
    s = np.array([seuils[g] for g in groupe])
    return np.asarray(proba) >= s


def seuils_equitables(y, proba, valeur, groupe, c, ecart_max):
    """Correction d'equite (egalite des chances) : un seuil par groupe, choisi pour maximiser le
    gain sous la contrainte 'ecart de rappel entre groupes <= ecart_max'."""
    from sklearn.metrics import recall_score
    y, groupe = np.asarray(y), np.asarray(groupe).astype(str)
    valeurs_g = sorted(str(g) for g in set(groupe))
    grille = np.round(np.arange(0.05, 0.951, 0.01), 2)
    # gain et rappel de chaque groupe pour chaque seuil (le gain total est la somme des groupes)
    par_g = {}
    for g in valeurs_g:
        m = groupe == g
        par_g[g] = [(s, gain_campagne(y[m], proba[m] >= s, valeur[m], c),
                     recall_score(y[m], proba[m] >= s, zero_division=0)) for s in grille]
    if len(valeurs_g) != 2:
        raise ValueError("prevu pour deux groupes")
    a, b = valeurs_g
    meilleur = None
    for sa, ga, ra in par_g[a]:
        for sb, gb, rb in par_g[b]:
            if abs(ra - rb) <= ecart_max and (meilleur is None or ga + gb > meilleur[0]):
                meilleur = (ga + gb, {a: float(sa), b: float(sb)}, abs(ra - rb))
    return meilleur  # (gain, seuils, ecart) ou None
