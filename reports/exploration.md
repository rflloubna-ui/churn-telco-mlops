# Exploration du jeu Telco Customer Churn

- Dimensions : 7043 lignes x 21 colonnes
- Identifiants uniques (customerID) : 7043
- Taux d'attrition (Churn = Yes) : 26.5%
- TotalCharges vide (texte ' ') : 11 lignes, toutes avec tenure = [np.int64(0)]
- Valeurs manquantes (NaN) : 0

## Attrition par segment

- Contract : Month-to-month 42.7% ; One year 11.3% ; Two year 2.8%
- InternetService : Fiber optic 41.9% ; DSL 19.0% ; No 7.4%
- PaymentMethod : Electronic check 45.3% ; Mailed check 19.1% ; Bank transfer (automatic) 16.7% ; Credit card (automatic) 15.2%
- SeniorCitizen : 1 41.7% ; 0 23.6%
- gender : Female 26.9% ; Male 26.2%

## Variables numeriques

                 mean    50%    min     max
tenure          32.37  29.00   0.00   72.00
MonthlyCharges  64.76  70.35  18.25  118.75
