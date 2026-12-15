"""Exploration du jeu brut : affiche les chiffres utiles au cadrage et les ecrit
dans reports/exploration.md."""
import pandas as pd

from commun import RACINE, lire_params


def main():
    df = pd.read_csv(RACINE / lire_params()["donnees"]["brut"])
    lignes = []

    def ecrire(texte=""):
        print(texte)
        lignes.append(texte)

    taux = (df["Churn"] == "Yes").mean()
    ecrire("# Exploration du jeu Telco Customer Churn\n")
    ecrire(f"- Dimensions : {df.shape[0]} lignes x {df.shape[1]} colonnes")
    ecrire(f"- Identifiants uniques (customerID) : {df['customerID'].nunique()}")
    ecrire(f"- Taux d'attrition (Churn = Yes) : {taux:.1%}")
    vides = (df["TotalCharges"].astype(str).str.strip() == "").sum()
    ecrire(f"- TotalCharges vide (texte ' ') : {vides} lignes, toutes avec tenure = "
           f"{sorted(df.loc[df['TotalCharges'].astype(str).str.strip() == '', 'tenure'].unique())}")
    ecrire(f"- Valeurs manquantes (NaN) : {int(df.isna().sum().sum())}")
    ecrire("\n## Attrition par segment\n")
    for col in ["Contract", "InternetService", "PaymentMethod", "SeniorCitizen", "gender"]:
        t = df.groupby(col)["Churn"].apply(lambda s: (s == "Yes").mean()).sort_values(ascending=False)
        ecrire(f"- {col} : " + " ; ".join(f"{k} {v:.1%}" for k, v in t.items()))
    ecrire("\n## Variables numeriques\n")
    num = df[["tenure", "MonthlyCharges"]].describe().T[["mean", "50%", "min", "max"]].round(2)
    ecrire(num.to_string())
    (RACINE / "reports").mkdir(exist_ok=True)
    (RACINE / "reports" / "exploration.md").write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("\n-> reports/exploration.md")


if __name__ == "__main__":
    main()
