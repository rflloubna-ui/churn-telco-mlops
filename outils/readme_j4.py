p='README.md'; s=open(p,encoding='utf-8').read()
bloc='''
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
'''
s=s.replace("\n## 4. Installation", bloc + "\n## 4. Installation")
i=s.find("## 5. Architecture"); j=s.find("## 6. Usage")
s=s[:i]+'''## 5. Architecture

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

'''+s[j:]
s=s.replace('''| J3 - service | code de l'API, des tests, du Dockerfile et de l'interface Streamlit |''','''| J3 - service | code de l'API, des tests, du Dockerfile et de l'interface Streamlit |
| J4 - soutenance | code SHAP, surveillance de dérive, rollback ; premiers jets de la fiche modèle, de la procédure et du schéma, relus et validés par l'auteure |''')
open(p,'w',encoding='utf-8').write(s)
