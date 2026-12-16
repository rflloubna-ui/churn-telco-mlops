# Rapport de derive

Reference : jeu d'entrainement (4225 clients). Seuils PSI : attention > 0.1, alerte > 0.2. Le 'mois derive' est une simulation : facture +15%, 30% des contrats engages repassent sans engagement.

## Mois normal

| Variable | PSI | Etat |
|---|---|---|
| MonthlyCharges | 0.015 | stable |
| tenure | 0.013 | stable |
| TotalCharges | 0.009 | stable |
| OnlineBackup | 0.004 | stable |
| StreamingTV | 0.004 | stable |
| MultipleLines | 0.004 | stable |
| PhoneService | 0.003 | stable |
| StreamingMovies | 0.001 | stable |
| *scores predits* | 0.015 | stable |

AUC-PR du mois : 0.655 (reference validation 0.646). Probabilite moyenne : 26.4% (reference 26.5%).

**Decision : rien a faire**

## Mois derive

| Variable | PSI | Etat |
|---|---|---|
| MonthlyCharges | 0.942 | ALERTE |
| Contract | 0.075 | stable |
| tenure | 0.013 | stable |
| TotalCharges | 0.009 | stable |
| OnlineBackup | 0.004 | stable |
| StreamingTV | 0.004 | stable |
| MultipleLines | 0.004 | stable |
| PhoneService | 0.003 | stable |
| *scores predits* | 0.070 | stable |

AUC-PR du mois : 0.649 (reference validation 0.646). Probabilite moyenne : 29.9% (reference 26.5%).

**Decision : REENTRAINER** - derive sur une variable importante (SHAP) : MonthlyCharges
