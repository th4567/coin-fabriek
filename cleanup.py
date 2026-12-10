"""Ruimt zelf oude/ongebruikte bestanden op."""
import time, shutil
import config
from store import coins, log


def run(days=7):
    used = {c.get("image") for c in coins()} | {"agree.png", "disagree.png"}
    n = 0
    for p in config.IMAGES.glob("*"):
        if p.name not in used and time.time() - p.stat().st_mtime > days * 86400:
            p.unlink()
            n += 1
    for p in list(config.BASE.rglob("__pycache__")) + list(config.DATA.glob("*.tmp")):
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    if n:
        log(f"opgeruimd: {n} oude afbeeldingen")
