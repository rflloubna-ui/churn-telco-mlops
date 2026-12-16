"""Interface web (jalon J3) pour l'equipe marketing : un client ou un fichier de clients.

Lancer :  streamlit run web/app.py
Reglages : variables d'environnement API_URL (defaut http://localhost:8000) et API_KEY.
"""
import io
import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000").rstrip("/")
API_KEY = os.environ.get("API_KEY", "")
DELAI = 10

st.set_page_config(page_title="Risque de départ client", page_icon="📞", layout="centered")


def appeler(methode, chemin, **kw):
    """Appelle l'API et renvoie (donnees, message_erreur). Ne leve jamais d'exception."""
    try:
        r = requests.request(methode, API_URL + chemin, headers={"X-API-Key": API_KEY}, timeout=DELAI, **kw)
    except requests.ConnectionError:
        return None, ("Le service de prédiction est injoignable (hors ligne). Vérifiez que l'API est "
                      "démarrée, puis réessayez. Aucune donnée n'a été perdue.")
    except requests.Timeout:
        return None, f"Le service n'a pas répondu en {DELAI} secondes. Réessayez dans un instant."
    if r.status_code == 401:
        return None, "Accès refusé : la clé API est absente ou incorrecte. Contactez l'équipe technique."
    if r.status_code == 422:
        details = r.json().get("detail", [])
        lignes = [f"- {' > '.join(str(x) for x in d.get('loc', [])[1:])} : {d.get('msg')}" for d in details][:10]
        return None, "Certaines informations ne sont pas valides :\n" + "\n".join(lignes)
    if r.status_code >= 400:
        return None, f"Erreur du service ({r.status_code}). Réessayez plus tard."
    return r.json(), None


# ---- bandeau : etat du service et version du modele
etat, erreur_etat = appeler("GET", "/sante")
with st.sidebar:
    st.header("Service")
    if etat:
        st.success("En ligne")
        st.caption(f"Modèle : {etat['version_modele']}")
    else:
        st.error("Hors ligne")
        st.caption(erreur_etat)
        if st.button("Réessayer"):
            st.rerun()

st.title("Risque de départ d'un client")
st.write("Estimez si un client risque de résilier et s'il faut lui proposer une offre de fidélisation.")

onglet_un, onglet_fichier = st.tabs(["Un client", "Un fichier de clients"])

OUI_NON = {"Oui": "Yes", "Non": "No"}
CONTRATS = {"Sans engagement (mois par mois)": "Month-to-month", "1 an": "One year", "2 ans": "Two year"}
INTERNET = {"Fibre": "Fiber optic", "ADSL": "DSL", "Pas d'internet": "No"}
PAIEMENT = {"Chèque électronique": "Electronic check", "Chèque papier": "Mailed check",
            "Virement automatique": "Bank transfer (automatic)", "Carte bancaire automatique": "Credit card (automatic)"}
SERVICES = {"OnlineSecurity": "Sécurité en ligne", "OnlineBackup": "Sauvegarde en ligne",
            "DeviceProtection": "Protection de l'appareil", "TechSupport": "Assistance technique",
            "StreamingTV": "TV en streaming", "StreamingMovies": "Films en streaming"}

with onglet_un:
    with st.form("client"):
        c1, c2 = st.columns(2)
        anciennete = c1.number_input("Ancienneté (mois)", 0, 120, 12)
        facture = c2.number_input("Facture mensuelle", 1.0, 500.0, 70.0, step=5.0)
        contrat = c1.selectbox("Contrat", list(CONTRATS))
        paiement = c2.selectbox("Mode de paiement", list(PAIEMENT))
        internet = c1.selectbox("Internet", list(INTERNET))
        telephone = c2.radio("Ligne téléphonique", list(OUI_NON), horizontal=True)
        st.caption("Services souscrits (ignorés si le client n'a pas internet)")
        choix = {k: st.checkbox(v) for k, v in SERVICES.items()}
        c3, c4 = st.columns(2)
        senior = c3.radio("Client senior (65 ans et +)", list(OUI_NON), index=1, horizontal=True)
        genre = c4.radio("Genre", ["Femme", "Homme"], horizontal=True)
        conjoint = c3.radio("Vit en couple", list(OUI_NON), index=1, horizontal=True)
        enfants = c4.radio("Personnes à charge", list(OUI_NON), index=1, horizontal=True)
        sans_papier = c3.radio("Facture électronique", list(OUI_NON), horizontal=True)
        envoye = st.form_submit_button("Estimer le risque", type="primary")

    if envoye:
        sans_internet = INTERNET[internet] == "No"
        client = {
            "gender": "Female" if genre == "Femme" else "Male", "SeniorCitizen": OUI_NON[senior],
            "Partner": OUI_NON[conjoint], "Dependents": OUI_NON[enfants], "tenure": int(anciennete),
            "PhoneService": OUI_NON[telephone],
            "MultipleLines": "No phone service" if telephone == "Non" else "No",
            "InternetService": INTERNET[internet], "Contract": CONTRATS[contrat],
            "PaperlessBilling": OUI_NON[sans_papier], "PaymentMethod": PAIEMENT[paiement],
            "MonthlyCharges": float(facture),
            **{k: ("No internet service" if sans_internet else ("Yes" if v else "No")) for k, v in choix.items()},
        }
        res, err = appeler("POST", "/predire", json=client)
        if err:
            st.error(err)
        else:
            p = res["probabilite_depart"]
            st.metric("Probabilité de départ", f"{p:.0%}")
            if res["a_contacter"]:
                st.warning(f"À contacter : proposer une offre de fidélisation. "
                           f"Gain attendu de l'offre : {res['gain_attendu_offre']:,.0f}")
            else:
                st.success("Pas prioritaire pour la campagne.")
            st.caption(f"Résultat donné par {res['version_modele']}. C'est une estimation, pas une certitude : "
                       "la décision finale revient au conseiller.")

with onglet_fichier:
    st.write("Fichier CSV avec les colonnes du fichier Telco (customerID, gender, SeniorCitizen, tenure, …).")
    fichier = st.file_uploader("Fichier des clients du mois", type="csv")
    if fichier is not None:
        try:
            df = pd.read_csv(fichier, dtype=str)
        except Exception:
            st.error("Ce fichier n'est pas un CSV lisible.")
            st.stop()
        df = df.drop(columns=["Churn"], errors="ignore")
        if "SeniorCitizen" in df:
            df["SeniorCitizen"] = df["SeniorCitizen"].replace({"0": "No", "1": "Yes"})
        for col in ["tenure"]:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
        for col in ["MonthlyCharges", "TotalCharges"]:
            if col in df:
                df[col] = pd.to_numeric(df[col].str.strip(), errors="coerce")
        df = df.astype(object).where(df.notna(), None)
        st.write(f"{len(df)} clients lus.")
        if len(df) > 1000:
            st.warning("Seuls les 1 000 premiers clients sont envoyés.")
            df = df.head(1000)
        if st.button("Calculer le ciblage", type="primary"):
            res, err = appeler("POST", "/predire_lot", json={"clients": df.to_dict(orient="records")})
            if err:
                st.error(err)
            else:
                sortie = pd.DataFrame(res).sort_values("gain_attendu_offre", ascending=False)
                n = int(sortie["a_contacter"].sum())
                st.success(f"{n} clients à contacter sur {len(sortie)}.")
                st.dataframe(sortie, hide_index=True)
                tampon = io.StringIO()
                sortie.to_csv(tampon, index=False)
                st.download_button("Télécharger la liste", tampon.getvalue(), "ciblage.csv", "text/csv")
