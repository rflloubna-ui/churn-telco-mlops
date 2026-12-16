# Comparaison des modeles (validation, 1409 clients)

16 essais au total.

| Famille | Meilleur essai | AUC-PR | F1 | Seuil | Gain validation | Durée (s) |
|---|---|---|---|---|---|---|
| gradient_boosting | gradient_boosting-13 | 0.646 | 0.646 | 0.35 | 22,040 | 0.4 |
| reference_logreg | reference_logreg-06 | 0.643 | 0.620 | 0.46 | 22,002 | 0.1 |
| foret_aleatoire | foret_aleatoire-10 | 0.636 | 0.631 | 0.30 | 21,935 | 0.7 |
| automl_flaml | automl_flaml-16 | 0.634 | 0.624 | 0.33 | 21,849 | 60.1 |
