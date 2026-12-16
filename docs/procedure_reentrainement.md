# Procédure : surveillance, réentraînement, retour en arrière

Toutes les commandes se lancent depuis la racine du projet, avec le `.venv` activé.

## 1. Chaque mois : surveiller

1. Placer l'extraction du mois dans `data/processed/` et indiquer son chemin dans `params.yaml`
   (`ciblage.clients_du_mois`).
2. `dvc repro surveiller` puis lire `monitoring/rapport_derive.md`.
3. Si la décision est **rien à faire** : lancer le ciblage (`dvc repro cibler`) et envoyer
   `reports/ciblage.csv` à l'équipe marketing.
4. Le mois suivant, quand les vrais départs sont connus, les ajouter au fichier et relancer la
   surveillance : l'AUC-PR du mois est comparée à celle de validation.

## 2. Si le rapport dit « RÉENTRAÎNER »

1. Ajouter les nouvelles données étiquetées à `data/raw/` puis `dvc add data/raw/telco.csv`
   (l'ancienne version reste récupérable par Git + DVC).
2. `dvc repro` : nouvelle préparation, 16 essais MLflow, nouvelle version dans le registre avec
   l'alias `challenger`.
3. L'étape `evaluer` ne promeut la nouvelle version `champion` **que si** les critères du README sont
   remplis (AUC-PR, gain, équité). L'ancienne version reçoit l'alias `precedent`.
   Sinon le champion actuel reste en place : rien n'est déployé.
4. Vérifier `reports/metrics.json`, `reports/explicabilite.md`, puis commit + `dvc push`.
5. Nouvelle image : `docker build -t churn-telco-api:v<N> .` puis remplacer le conteneur
   (`docker rm -f churn-api` et `docker run ... churn-telco-api:v<N>`). Les anciennes images
   restent sur la machine.

## 3. Retour en arrière (rollback)

Si la nouvelle version se comporte mal en production (plaintes, gain en baisse, erreur) :

1. **Batch mensuel :** `python monitoring/rollback.py`. L'alias `champion` revient à la version
   `precedent` ; la version retirée garde `precedent` pour pouvoir annuler. Pas de réentraînement.
   `python monitoring/rollback.py --etat` affiche les versions et alias.
2. **API :** relancer l'image précédente :
   `docker rm -f churn-api` puis `docker run -d --name churn-api -p 8000:8000 --env-file .env churn-telco-api:v<N-1>`.
3. **Fichiers du projet :** `git checkout <commit> -- dvc.lock models/modele.json` puis
   `dvc checkout models/modele.joblib`.
4. Noter l'incident (date, cause, version) dans le README.
