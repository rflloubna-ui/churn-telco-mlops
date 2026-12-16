from _commun import cmd, commit, log

log("=== J2 pipeline : debut ===")
code, _ = cmd("dvc", "repro")
if code != 0:
    log("ERREUR : dvc repro a echoue, arret")
    raise SystemExit(1)
cmd("dvc", "push")
cmd("dvc", "dag")
cmd("dvc", "metrics", "show")
cmd("git", "status", "--short")
commit("J2 : pipeline DVC (preparer, entrainer, evaluer, cibler), 16 essais MLflow, registre, seuils equitables")
cmd("git", "push")
cmd("git", "log", "--oneline", "-5")
log("=== J2 pipeline : fin ===")
