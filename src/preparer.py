"""Etape DVC 'preparer' : nettoyage et decoupage entrainement / validation / test."""
import pandas as pd
from sklearn.model_selection import train_test_split

from commun import RACINE, lire_params
from metier import CIBLE, nettoyer

p = lire_params()
pp = p["preparation"]
df = nettoyer(pd.read_csv(RACINE / p["donnees"]["brut"]))

reste, test = train_test_split(df, test_size=pp["part_test"], stratify=df[CIBLE], random_state=pp["graine"])
part_val = pp["part_validation"] / (1 - pp["part_test"])
train, val = train_test_split(reste, test_size=part_val, stratify=reste[CIBLE], random_state=pp["graine"])

sortie = RACINE / "data" / "processed"
sortie.mkdir(parents=True, exist_ok=True)
for nom, d in [("train", train), ("val", val), ("test", test)]:
    d.to_csv(sortie / f"{nom}.csv", index=False)
    print(f"{nom:5s} : {len(d):5d} clients, attrition {d[CIBLE].mean():.1%}")
