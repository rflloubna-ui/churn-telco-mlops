# Image de l'API d'attrition (jalon J3)
# Ordre des couches pensé pour le cache : ce qui change le moins en premier.
#   1. image de base  2. dependances  3. code  4. modele (change a chaque reentrainement)
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app
RUN useradd --create-home --uid 1000 appli

# 2. dependances : reinstallees seulement si requirements-api.txt change
COPY requirements-api.txt .
RUN pip install -r requirements-api.txt

# 3. code et reglages
COPY params.yaml .
COPY src/metier.py src/
COPY api/ api/

# 4. modele (sortie de 'dvc repro')
COPY models/modele.joblib models/modele.json models/

USER appli
EXPOSE 8000
# La cle API n'est pas dans l'image : elle est donnee au lancement (docker run -e API_KEY=...)
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/sante')"
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
