# Prévision de l'attrition chez un opérateur télécom (sujet 18)

Projet du module **Déploiement d'applications intelligentes** - EMSI 5IIR, 2026-2027.
Auteure : Rhoufal Loubna (projet individuel)

## 1. Problème métier

Chaque mois, l'opérateur veut repérer les clients susceptibles de résilier leur abonnement
pour leur proposer une offre de fidélisation. Le budget de la campagne est limité :
on ne peut pas contacter tout le monde, il faut choisir qui cibler.

## 2. Métrique et critère de succès

**Pourquoi pas l'exactitude.** Seuls 26,5 % des clients résilient. Un modèle qui répond « reste »
pour tout le monde aurait 73,5 % d'exactitude et ne servirait à rien.

**Métrique technique : AUC-PR** (aire sous la courbe précision-rappel) sur la classe « part ».
Elle mesure la capacité à classer les clients à risque en tête de liste, sans dépendre d'un seuil,
et elle reste informative quand la classe positive est minoritaire. On suit aussi le rappel, la
précision et le F1 de la classe « part ».

**Métrique métier : gain net de la campagne.** Contacter un client coûte le prix de l'offre ;
garder un client qui serait parti rapporte sa marge. Le seuil de ciblage est choisi pour
maximiser ce gain, pas fixé à 0,5. Les hypothèses (coût de l'offre, taux de succès, marge) sont
dans `params.yaml` et seront précisées au jalon J2.

**Critère de succès chiffré** (sur le jeu de test, 25 %, graine 42) :
- AUC-PR ≥ 0,60, soit plus du double du hasard (0,27) ;
- gain net de la campagne positif et supérieur d'au moins 50 % à celui d'un ciblage au hasard
  du même nombre de clients ;
- écart de rappel entre les groupes « senior » et « non senior » inférieur à 10 points.

## 3. Données

| Élément | Valeur |
|---|---|
| Jeu | Telco Customer Churn (IBM) |
| Source | dépôt GitHub `IBM/telco-customer-churn-on-icp4d`, fichier `data/Telco-Customer-Churn.csv` |
| Licence | Apache License 2.0 (licence du dépôt) |
| Date de collecte | 15/12/2026 (téléchargement) |
| Taille / MD5 | 970 457 octets / `3b0bfab28a8101b4e4fdd08025a5c235` |
| Contenu | 7 043 clients, 21 colonnes, cible `Churn` (Yes / No) |

Les données sont fictives (jeu d'exemple IBM) : elles ne contiennent aucune donnée personnelle
réelle (loi 09-08). Le fichier n'est pas dans Git : il est versionné par DVC
(`data/raw/telco.csv.dvc`) et stocké dans le dossier `../dvc-stockage-churn`.

Pour le récupérer : `dvc pull` (ou `python src/telecharger.py`, qui vérifie l'empreinte).
Exploration : `python src/explorer.py` (résultats dans `reports/exploration.md`).

## 4. Installation

*À compléter : trois commandes (installer, démarrer le serveur, lancer le pipeline).*

## 5. Architecture

*À compléter au jalon J4 : schéma.*

## 6. Usage d'un assistant IA

Conformément à l'annexe B du catalogue, nous déclarons l'usage d'un assistant IA (Claude, Anthropic) :

| Étape | Usage |
|---|---|
| Étape 0 - mise en place | création de l'arborescence, du .gitignore et du script d'installation |
| J1 - cadrage | scripts de téléchargement et d'exploration, mise en place de DVC, rédaction du cadrage |

*Tableau mis à jour à chaque étape.*
