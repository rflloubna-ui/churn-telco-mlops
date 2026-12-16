# Explicabilite SHAP (jeu de test)

Modele : gradient boosting, 1409 clients.
Valeur de base (log-odds moyen) : -1.569

## Importance globale

| Rang | Variable | Importance | Lecture |
|---|---|---|---|
| 1 | Contract | 0.841 | risque le plus haut : Month-to-month ; le plus bas : Two year |
| 2 | tenure | 0.341 | plus tenure est eleve, plus le risque baisse |
| 3 | MonthlyCharges | 0.280 | plus MonthlyCharges est eleve, plus le risque monte |
| 4 | OnlineSecurity | 0.200 | risque le plus haut : No ; le plus bas : No internet service |
| 5 | TechSupport | 0.187 | risque le plus haut : No ; le plus bas : No internet service |
| 6 | InternetService | 0.180 | risque le plus haut : Fiber optic ; le plus bas : DSL |
| 7 | PaymentMethod | 0.116 | risque le plus haut : Electronic check ; le plus bas : Credit card (automatic) |
| 8 | TotalCharges | 0.093 | plus TotalCharges est eleve, plus le risque baisse |
| 9 | MultipleLines | 0.083 | risque le plus haut : No phone service ; le plus bas : No |
| 10 | PaperlessBilling | 0.079 | risque le plus haut : Yes ; le plus bas : No |

## Explications locales

- **Risque fort** - client 5178-LMXOP, probabilite 89% (parti en realite : oui) : Contract +0.93, tenure +0.92, MonthlyCharges +0.37, TechSupport +0.26
- **Risque moyen** - client 3331-HQDTW, probabilite 35% (parti en realite : oui) : Contract +0.67, MonthlyCharges +0.52, tenure -0.29, OnlineSecurity -0.22
- **Risque faible** - client 4277-BWBML, probabilite 1% (parti en realite : non) : Contract -1.12, tenure -0.83, MonthlyCharges -0.43, TechSupport -0.20
