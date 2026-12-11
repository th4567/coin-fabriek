import os, pathlib

BASE = pathlib.Path(__file__).resolve().parent
DATA = BASE / "data"
IMAGES = DATA / "images"
EXAMPLES = BASE / "voorbeelden"
SITE_DIR = BASE / "website"
for _p in (DATA, IMAGES):
    _p.mkdir(parents=True, exist_ok=True)


def _load_env():
    p = BASE / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        v = v.split(" #", 1)[0].strip().strip('"').strip("'")
        os.environ.setdefault(k.strip(), v)


_load_env()


def env(key, default=""):
    return os.environ.get(key, default)


def flag(key, default=True):
    return env(key, str(default)).strip().lower() in ("1", "true", "yes", "ja")


DRY_RUN = flag("DRY_RUN", True)
BRAND = env("BRAND", "limitlesslarp")
COIN_NAME = env("COIN_NAME", BRAND)  # elke coin krijgt deze naam
EXAMPLE_CHANCE = float(env("EXAMPLE_CHANCE", "0.4"))  # kans dat de bot direct een van jouw voorbeeldfoto's gebruikt
SITE_URL = env("SITE_URL", "").rstrip("/")
COIN_INTERVAL_MIN = int(env("COIN_INTERVAL_MIN", "45"))
STATEMENT_HOUR = int(env("STATEMENT_HOUR", "16"))
TIMEZONE = "America/New_York"
IMAGE_SEARCH_SECONDS = int(env("IMAGE_SEARCH_SECONDS", "30"))
NORMAL_DEV_BUY = float(env("NORMAL_DEV_BUY_SOL", "0") or 0)
STATEMENT_DEV_BUY = float(env("STATEMENT_DEV_BUY_SOL", "0") or 0)
PUMPPORTAL_API_KEY = env("PUMPPORTAL_API_KEY")
WALLET_PRIVATE_KEY = env("WALLET_PRIVATE_KEY")  # bestaande wallet (base58); dan tekent de bot zelf
WALLET_PUBLIC_KEY = env("WALLET_PUBLIC_KEY")
MARKET_REFRESH_MIN = int(env("MARKET_REFRESH_MIN", "10"))
PROFILE_URL = env("PROFILE_URL") or "https://pump.fun/profile/limitlesslarp"
PROFILE_URL = PROFILE_URL.replace("pump.fun/u/limitlesslarp", "pump.fun/profile/limitlesslarp")  # oude link in .env of GitHub-secret
AGREE_COIN = env("AGREE_COIN")        # optioneel: link of mint van je zelfgemaakte agreelarp-coin
DISAGREE_COIN = env("DISAGREE_COIN")
MIN_BALANCE_SOL = float(env("MIN_BALANCE_SOL", "0.02"))  # onder dit saldo stopt de bot met lanceren
PINATA_JWT = env("PINATA_JWT")  # optioneel: gratis Pinata-account voor permanente IPFS-opslag
RPC_URL = env("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
ANTHROPIC_API_KEY = env("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = env("ANTHROPIC_MODEL", "claude-sonnet-5-5")
PEXELS_API_KEY = env("PEXELS_API_KEY")
UNSPLASH_KEY = env("UNSPLASH_ACCESS_KEY")
DEPLOY = flag("DEPLOY", False)
