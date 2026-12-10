import subprocess
import config
from store import log


def push():
    """Zet de site online via git (GitHub Pages). Alleen als DEPLOY=true in .env en de map een git-repo is."""
    if not config.DEPLOY:
        return
    if config.DRY_RUN:
        log("DRY_RUN staat aan: niets online gezet (er kan demo-data in de site zitten)")
        return
    try:
        run = lambda *a: subprocess.run(["git", "-C", str(config.BASE), *a], check=True, capture_output=True, text=True)
        run("add", "website", "data/coins.json", "data/statements.json", "data/state.json", "data/used.json", "data/market.json")
        if run("status", "--porcelain").stdout.strip():
            run("commit", "-m", "update")
            run("push")
            log("website gepusht")
    except Exception as ex:
        log(f"deploy mislukt: {ex}")
