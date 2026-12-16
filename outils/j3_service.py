"""J3 : tests de l'API, image Docker, essai du conteneur, commit."""
import json
import secrets
import time

import requests

from _commun import RACINE, cmd, commit, log

log("=== J3 service : debut ===")

# 1. Tests automatiques de l'API (hors Docker)
code, _ = cmd("python", "-m", "pytest", "-v", "tests")
if code != 0:
    log("ERREUR : tests en echec, arret")
    raise SystemExit(1)
log("Latence mesuree par les tests : " + (RACINE / "reports/latence.json").read_text(encoding="utf-8"))

# 2. Cle API : generee une fois, gardee dans .env (exclu de Git)
env_fichier = RACINE / ".env"
if not env_fichier.exists():
    env_fichier.write_text(f"API_KEY={secrets.token_urlsafe(24)}\n", encoding="utf-8")
cle = env_fichier.read_text(encoding="utf-8").split("=", 1)[1].strip()
log("Cle API : enregistree dans .env (non versionne)")

# 3. Image Docker : deux constructions pour montrer le cache
if cmd("docker", "info", "--format", "{{.ServerVersion}}")[0] != 0:
    log("ERREUR : moteur Docker arrete (lancer Docker Desktop)")
    raise SystemExit(1)
for essai in (1, 2):
    debut = time.time()
    code, _ = cmd("docker", "build", "-t", "churn-telco-api:1.0", ".", montrer=(essai == 1))
    log(f"docker build n{essai} : code {code}, {time.time() - debut:.1f} s"
        + (" (couches en cache)" if essai == 2 else ""))
    if code != 0:
        raise SystemExit(1)
cmd("docker", "images", "churn-telco-api", "--format", "{{.Repository}}:{{.Tag}}  {{.Size}}")
cmd("docker", "history", "churn-telco-api:1.0", "--format", "{{.Size}}\t{{.CreatedBy}}", "--no-trunc=false")

# 4. Essai du conteneur
cmd("docker", "rm", "-f", "churn-api", montrer=False)
cmd("docker", "run", "-d", "--name", "churn-api", "-p", "8000:8000", "-e", f"API_KEY={cle}", "churn-telco-api:1.0")
url = "http://localhost:8000"
for _ in range(30):
    try:
        if requests.get(url + "/sante", timeout=2).ok:
            break
    except requests.RequestException:
        time.sleep(1)
log("GET /sante : " + requests.get(url + "/sante", timeout=5).text)
client = json.loads((RACINE / "tests/exemple_client.json").read_text(encoding="utf-8"))
r = requests.post(url + "/predire", json=client, timeout=5)
log(f"POST /predire sans cle : {r.status_code} {r.text}")
r = requests.post(url + "/predire", json=client, headers={"X-API-Key": cle}, timeout=5)
log(f"POST /predire avec cle : {r.status_code} {r.text}  (latence {r.headers.get('X-Latence-ms')} ms)")
r = requests.post(url + "/predire", json={**client, "Contract": "Three year"}, headers={"X-API-Key": cle}, timeout=5)
log(f"POST /predire contrat invalide : {r.status_code} {r.text[:200]}")
mesures = []
for _ in range(100):
    debut = time.perf_counter()
    requests.post(url + "/predire", json=client, headers={"X-API-Key": cle}, timeout=5)
    mesures.append((time.perf_counter() - debut) * 1000)
mesures.sort()
lat = {"appels": 100, "p50_ms": round(mesures[49], 2), "p95_ms": round(mesures[94], 2), "max_ms": round(mesures[-1], 2)}
(RACINE / "reports/latence_docker.json").write_text(json.dumps(lat, indent=2), encoding="utf-8")
log(f"Latence via Docker (100 appels HTTP) : {lat}")
log("GET /metriques : " + requests.get(url + "/metriques", headers={"X-API-Key": cle}, timeout=5).text)
cmd("docker", "ps", "--filter", "name=churn-api", "--format", "{{.Names}}  {{.Status}}  {{.Ports}}")
log("Le conteneur churn-api reste demarre pour l'interface web (docker stop churn-api pour l'arreter)")

# 5. Commit
cmd("git", "status", "--short")
commit("J3 : API FastAPI (validation, cle, latence), 13 tests, image Docker, interface Streamlit")
cmd("git", "push")
log("=== J3 service : fin ===")
