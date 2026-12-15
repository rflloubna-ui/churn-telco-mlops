"""Telecharge le jeu Telco Customer Churn et verifie son empreinte MD5."""
import hashlib
import sys
import urllib.request

from commun import RACINE, lire_params


def main():
    p = lire_params()["donnees"]
    cible = RACINE / p["brut"]
    cible.parent.mkdir(parents=True, exist_ok=True)
    if not cible.exists():
        print(f"Telechargement : {p['url']}")
        urllib.request.urlretrieve(p["url"], cible)
    contenu = cible.read_bytes()
    md5 = hashlib.md5(contenu).hexdigest()
    print(f"Fichier : {cible.relative_to(RACINE)} | {len(contenu)} octets | MD5 {md5}")
    if md5 != p["md5"]:
        sys.exit(f"ERREUR : MD5 attendu {p['md5']}")
    print("Empreinte conforme.")


if __name__ == "__main__":
    main()
