"""Relie le depot local au depot GitHub public et envoie les commits."""
from _commun import cmd, log

URL = "https://github.com/rflloubna-ui/churn-telco-mlops.git"
log("=== Publication GitHub : debut ===")
code, remotes = cmd("git", "remote", montrer=False)
if "origin" in remotes.split():
    cmd("git", "remote", "set-url", "origin", URL)
else:
    cmd("git", "remote", "add", "origin", URL)
cmd("git", "push", "-u", "origin", "main")
cmd("git", "status", "-sb")
log("=== Publication GitHub : fin ===")
