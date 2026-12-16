# Fiche modèle : churn-telco v1

*Format inspiré des « Model Cards » (Mitchell et al., 2019). Chiffres : `reports/metrics.json`,
`reports/explicabilite.md`, `monitoring/rapport_derive.md`.*

## 1. Identité

| Élément | Valeur |
|---|---|
| Nom / version | `churn-telco` v1 dans le registre MLflow, alias `champion` |
| Algorithme | gradient boosting (HistGradientBoostingClassifier, taux 0,05, profondeur 3) |
| Essai MLflow | `gradient_boosting-13` (16 essais comparés) |
| Entrée | 19 variables d'un client (contrat, ancienneté, facture, services, paiement, profil) |
| Sortie | probabilité de résilier ; décision « à contacter » ; gain attendu de l'offre |
| Auteure | Rhoufal Loubna, EMSI 5IIR, mini-projet MLOps sujet 18 |

## 2. Usage prévu

- **Prévu pour :** choisir chaque mois les clients à qui proposer une offre de fidélisation
  (remise, appel d'un conseiller). Le modèle **aide** l'équipe marketing, il ne décide pas seul.
- **Utilisateurs :** équipe marketing / relation client, via l'interface web ou le fichier mensuel.
- **Hors usage :** refuser un service, changer un prix, noter un client, ou toute décision défavorable
  au client. Le score n'est pas une mesure de « fidélité » ou de valeur d'une personne.

## 3. Données

Telco Customer Churn (IBM, licence Apache 2.0) : 7 043 clients **fictifs**, aucune donnée personnelle
réelle. Découpage stratifié 60 / 20 / 20 (entraînement / validation / test, graine 42). Le jeu de test
n'a servi qu'à la mesure finale. Limite : un seul instantané, sans date ; on ne sait pas de quel pays
ni de quelle période sont les clients.

## 4. Performances (test, 1 409 clients)

| Mesure | Valeur |
|---|---|
| AUC-PR (hasard = 0,27) | 0,655 |
| ROC-AUC | 0,844 |
| Clients ciblés | 611 (43 %) |
| Rappel / précision | 80,5 % / 49,3 % |
| Gain net de la campagne | 19 124 (hasard : 1 497 ; tout le monde : 3 451) |

Les quatre familles testées sont proches (AUC-PR 0,634 à 0,646 en validation). Une régression
logistique ferait presque aussi bien et serait plus simple à expliquer : c'est une alternative crédible.

## 5. Explicabilité (SHAP)

Les variables qui pèsent le plus : **type de contrat** (sans engagement = risque fort), **ancienneté**
(les nouveaux clients partent plus), **montant de la facture** (plus elle est élevée, plus le risque
monte), absence de **sécurité en ligne** ou d'**assistance technique**, **fibre**, paiement par
**chèque électronique**. Ces tendances sont cohérentes avec l'exploration du J1 et avec le bon sens
métier. Chaque prédiction peut être expliquée client par client (`reports/shap_local.png`).

## 6. Équité

Groupe surveillé : clients seniors / non seniors. Mesure : écart de **rappel** (part des vrais partants
repérés), car une offre de fidélisation est un avantage : un groupe moins repéré reçoit moins d'offres.

| | Seuil unique 0,35 | Seuils par groupe (retenu) |
|---|---|---|
| Rappel non seniors | 69,6 % | 80,1 % |
| Rappel seniors | 82,7 % | 81,6 % |
| Écart | 13,1 pts (au-dessus de 10) | 1,6 pt |
| Gain net | 20 290 | 19 124 (−6 %) |

L'écart hommes / femmes est de 3,6 points (sous la limite). **Point à discuter :** la correction
utilise l'âge (senior oui / non) dans la décision. C'est ce qui permet d'égaliser le rappel, mais
traiter différemment selon l'âge peut être contesté juridiquement ou éthiquement selon le pays. Le
choix doit être validé avec le métier et le juridique ; l'alternative est le seuil unique, plus
rentable mais moins équitable.

## 7. Limites et risques

- **Risque n'est pas effet (uplift).** Le modèle prédit qui va partir, pas qui restera *grâce à*
  l'offre. Certains clients à risque partiront quoi qu'on fasse ; d'autres, peu risqués, réagiraient
  bien à l'offre ; et une offre peut même réveiller l'envie de partir. Le taux de succès de 35 % est
  une hypothèse. Prochaine étape recommandée : un test A/B (une partie des clients ciblés ne reçoit
  pas l'offre) pour mesurer l'effet réel, puis un modèle d'uplift.
- **Hypothèses économiques** (marge 40 %, coût 30, succès 35 %) : à valider ; le seuil optimal change
  si elles changent (`params.yaml`, puis `dvc repro`).
- **Données anciennes et fictives :** les comportements réels évoluent (prix, concurrence). D'où la
  surveillance de la dérive.
- **Seuils choisis sur 1 409 clients de validation :** les gains des modèles sont proches, le choix
  du « meilleur » est en partie dû au hasard de l'échantillon.

## 8. Surveillance et maintenance

Chaque mois : PSI de chaque variable et des scores contre l'entraînement (attention > 0,10,
alerte > 0,20), puis AUC-PR quand les vrais départs sont connus (alerte si baisse > 0,05).
Réentraînement si alerte sur une variable importante, sur les scores ou sur l'AUC-PR.
Procédure complète : `docs/procedure_reentrainement.md`.
