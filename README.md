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

**Critère de succès chiffré** (sur le jeu de test, 20 % des clients, graine 42, jamais utilisé pour choisir le modèle ni le seuil) :
- AUC-PR ≥ 0,60, soit plus du double du hasard (0,27) ;
- gain net de la campagne positif et supérieur à celui d'un ciblage au hasard du même
  nombre de clients ;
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

## 3 bis. Pipeline et résultats (jalon J2)

Pipeline DVC (`dvc.yaml`, relancé par `dvc repro`) :

```
data/raw/telco.csv.dvc -> preparer -> entrainer -> evaluer -> cibler
```

| Étape | Rôle | Sorties |
|---|---|---|
| preparer | nettoyage (`TotalCharges` vide -> 0), découpage 60 / 20 / 20 stratifié | `data/processed/train, val, test.csv` |
| entrainer | 16 essais MLflow, choix sur la validation, seuils, registre (alias `challenger`) | `models/modele.joblib`, `reports/comparaison.md` |
| evaluer | mesure finale sur le test, équité, promotion `champion` si les critères sont remplis | `reports/metrics.json`, `reports/courbe_gain.png` |
| cibler | batch mensuel : charge `models:/churn-telco@champion`, produit la liste à contacter | `reports/ciblage.csv` |

Suivi des expériences : `mlflow ui --backend-store-uri sqlite:///mlflow.db` (expérience `churn-telco`).

**Comparaison (validation)** : régression logistique (référence simple, 8 réglages), forêt aléatoire (4),
gradient boosting (3), AutoML FLAML (1 essai de 60 s). Les quatre familles sont très proches
(AUC-PR entre 0,634 et 0,646). L'AutoML ne fait pas mieux que la régression logistique : sur ce jeu
de données, un modèle simple suffit presque. Le gradient boosting est retenu de justesse (meilleur gain).

**Résultats sur le test** (1 409 clients) :

| Mesure | Valeur |
|---|---|
| AUC-PR / ROC-AUC | 0,655 / 0,844 |
| Clients ciblés | 611 (rappel 80,5 %, précision 49,3 %) |
| Gain net de la campagne | 19 124 |
| Gain d'un ciblage au hasard (611 clients) | 1 497 |
| Gain si on contacte tout le monde | 3 451 |
| Écart de rappel seniors / non seniors | 1,6 point (13,1 points sans correction) |

**Équité.** Avec un seuil unique (0,35), le modèle repérait 82,7 % des seniors sur le départ mais
seulement 69,6 % des non seniors : 13 points d'écart, au-dessus de la limite de 10 fixée au J1.
Le modèle n'a donc pas été promu. Correction appliquée : un seuil par groupe (0,22 pour les non seniors,
0,36 pour les seniors), choisi sur la validation pour maximiser le gain sous la contrainte d'écart
(égalité des chances). Coût : environ 6 % de gain en moins (19 124 au lieu de 20 290). Utiliser l'âge
dans la décision est lui-même un choix à discuter (fiche modèle, J4).

**Hypothèses économiques** (`params.yaml`, à valider avec le métier) : marge 40 % de la facture,
valeur d'un client gardé = 12 mois de marge, coût d'une offre 30, 35 % des clients sur le départ
restent grâce à l'offre. Le modèle prédit le risque de départ, pas l'effet de l'offre (uplift) :
voir la discussion au J4.

## 3 ter. Service (jalon J3)

**API** (`api/main.py`, FastAPI) :

| Route | Clé | Rôle |
|---|---|---|
| `GET /sante` | non | état du service et version du modèle |
| `POST /predire` | oui | un client -> probabilité de départ, décision, gain attendu de l'offre |
| `POST /predire_lot` | oui | jusqu'à 1 000 clients |
| `GET /metriques` | oui | nombre d'appels, latence p50 / p95 |

- Validation Pydantic : valeurs autorisées pour chaque champ, bornes (ancienneté 0-120 mois, facture 0-500),
  champs en trop refusés, cohérence (pas de services internet sans internet). Erreur 422 sinon.
- Authentification : clé dans l'en-tête `X-API-Key`, lue dans la variable `API_KEY` (fichier `.env`,
  jamais versionné). Sans clé : 401. Le service refuse de démarrer si la clé n'est pas définie.
- Latence : en-tête `X-Latence-ms` sur chaque réponse et route `/metriques`.

**Tests** (`python -m pytest -v`) : 13 tests (santé, clé absente ou fausse, prédiction, sens du modèle,
5 entrées invalides, champ manquant, lot, latence). Latence mesurée sur le PC de développement :
p95 = 72 ms en direct, p95 = 58 ms par HTTP dans le conteneur Docker (objectif < 100 ms).

**Docker** : `docker build -t churn-telco-api:1.0 .` puis
`docker run -d --name churn-api -p 8000:8000 -e API_KEY=<cle> churn-telco-api:1.0`.
Les couches sont ordonnées pour le cache (base, dépendances, code, modèle) : une modification du code
ou un nouveau modèle ne réinstalle pas les dépendances (reconstruction en 4 s au lieu de plusieurs minutes).
Image de 675 Mo, utilisateur non root, contrôle de santé intégré.

**Interface web** (`streamlit run web/app.py`, avec `API_URL` et `API_KEY`) pour l'équipe marketing :
formulaire d'un client en français ou envoi du fichier des clients du mois, téléchargement de la liste
à contacter. Affiche la version du modèle. Si l'API est arrêtée, l'interface affiche « Hors ligne »
avec un bouton Réessayer au lieu de planter ; clé refusée, délai dépassé et saisies invalides donnent
un message clair.

## 3 quater. Explicabilité, équité, surveillance (jalon J4)

- **Fiche modèle :** [`docs/fiche_modele.md`](docs/fiche_modele.md) (usage prévu et interdit, données,
  performances, explicabilité, équité, limites dont l'uplift, maintenance).
- **SHAP** (`src/expliquer.py`, étape `expliquer`) : importance globale et explication de 3 clients.
  Le type de contrat pèse le plus, puis l'ancienneté et le montant de la facture
  ([`reports/explicabilite.md`](reports/explicabilite.md)).

  ![Importance SHAP](docs/images/shap_global.png)

- **Équité :** écart de rappel seniors / non seniors ramené de 13,1 à 1,6 point par des seuils par groupe
  (−6 % de gain). L'usage de l'âge dans la décision est discuté dans la fiche modèle.
- **Risque ou effet de l'offre (uplift) :** le modèle repère les clients sur le départ, pas ceux que
  l'offre fera rester. Recommandation : test A/B sur la première campagne, puis modèle d'uplift.
- **Dérive** (`monitoring/derive.py`, étape `surveiller`) : PSI par variable et sur les scores,
  AUC-PR quand les vrais départs sont connus. Sur un mois normal : rien à faire (PSI max 0,015). Sur un
  mois simulé avec +15 % de prix : alerte sur `MonthlyCharges` (PSI 0,94), réentraînement recommandé
  ([`monitoring/rapport_derive.md`](monitoring/rapport_derive.md)).
- **Réentraînement et rollback :** [`docs/procedure_reentrainement.md`](docs/procedure_reentrainement.md).
  Un nouveau modèle n'est promu `champion` que s'il passe les critères ; l'ancien garde l'alias
  `precedent` et `python monitoring/rollback.py` le remet en place en une commande.

## 4. Installation

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
dvc pull            # ou : python src/telecharger.py puis dvc repro
dvc repro           # preparer -> entrainer -> evaluer -> cibler
python -m pytest -v
docker build -t churn-telco-api:1.0 .
docker run -d --name churn-api -p 8000:8000 -e API_KEY=<cle> churn-telco-api:1.0
$env:API_KEY="<cle>"; streamlit run web/app.py
```

## 5. Architecture

```mermaid
flowchart LR
    A[(Telco CSV<br/>IBM)] -->|telecharger.py<br/>MD5| B[data/raw<br/>DVC]
    B --> C[preparer<br/>60/20/20]
    C --> D[entrainer<br/>16 essais]
    D <-->|suivi| M[(MLflow<br/>essais + registre)]
    D --> E[evaluer<br/>test, equite]
    E -->|alias champion| M
    E --> X[expliquer<br/>SHAP]
    M -->|models:/churn-telco@champion| F[cibler<br/>batch mensuel]
    F --> G[ciblage.csv<br/>marketing]
    D --> H[models/modele.joblib]
    H --> I[Image Docker<br/>FastAPI + cle API]
    I --> J[Interface Streamlit]
    C --> S[surveiller<br/>PSI, AUC-PR]
    S -->|alerte| R{Reentrainer ?}
    R -->|oui| B
    M -->|rollback.py| M
```

Tout le pipeline se relance avec `dvc repro` ; les réglages sont dans `params.yaml`.

## 6. Usage d'un assistant IA

Conformément à l'annexe B du catalogue, nous déclarons l'usage d'un assistant IA (Claude, Anthropic) :

| Étape | Usage |
|---|---|
| Étape 0 - mise en place | création de l'arborescence, du .gitignore et du script d'installation |
| J1 - cadrage | scripts de téléchargement et d'exploration, mise en place de DVC, rédaction du cadrage |
| J2 - pipeline | code des étapes DVC, des 16 essais MLflow, du registre, de la correction d'équité et du batch de ciblage |
| J3 - service | code de l'API, des tests, du Dockerfile et de l'interface Streamlit |
| J4 - soutenance | code SHAP, surveillance de dérive, rollback ; premiers jets de la fiche modèle, de la procédure et du schéma, relus et validés par l'auteure |

*Tableau mis à jour à chaque étape.*
