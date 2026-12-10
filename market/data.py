"""Haalt koersdata op voor de grafiekjes en de stemmen (GeckoTerminal, reserve: DexScreener). Geen API key nodig.
Stemmen = marktwaarde van de agree-coin tegenover de disagree-coin."""
import time, random, math
import requests
import config
from store import coins, load, save, log, DATA

MARKET = DATA / "market.json"
GT = "https://api.geckoterminal.com/api/v2"
H = {"Accept": "application/json;version=20230302", "User-Agent": "Mozilla/5.0"}


def _gecko(mint):
    r = requests.get(f"{GT}/networks/solana/tokens/{mint}/pools", headers=H, timeout=12)
    r.raise_for_status()
    pools = r.json()["data"]
    if not pools:
        raise ValueError("geen pool")
    at = pools[0]["attributes"]
    time.sleep(2.2)  # gratis limiet: ~30 verzoeken per minuut
    o = requests.get(f"{GT}/networks/solana/pools/{at['address']}/ohlcv/minute",
                     params={"aggregate": 15, "limit": 96, "currency": "usd"}, headers=H, timeout=12)
    o.raise_for_status()
    rows = o.json()["data"]["attributes"]["ohlcv_list"]
    series = [float(x[4]) for x in reversed(rows)]
    mcap = at.get("market_cap_usd") or at.get("fdv_usd")
    h24 = (at.get("price_change_percentage") or {}).get("h24")
    return {"series": series, "mcap": float(mcap) if mcap else None, "h24": float(h24) if h24 is not None else None}


def _dex(mint):
    r = requests.get(f"https://api.dexscreener.com/latest/dex/tokens/{mint}", timeout=12)
    r.raise_for_status()
    pairs = r.json().get("pairs") or []
    if not pairs:
        raise ValueError("geen pair")
    p = pairs[0]
    mc = p.get("marketCap") or p.get("fdv")
    return {"series": [], "mcap": float(mc) if mc else None, "h24": float((p.get("priceChange") or {}).get("h24") or 0)}


def _demo(seed):
    """Alleen in DRY_RUN: nepdata zodat je het ontwerp kunt zien. Staat op de site duidelijk als demo aangemerkt."""
    rnd = random.Random(seed)
    v, s = 1.0, []
    for _ in range(60):
        v *= 1 + rnd.uniform(-.06, .07)
        s.append(v)
    return {"series": s, "mcap": rnd.uniform(8e3, 9e4), "h24": None, "demo": True}


def _change(d):
    s = d.get("series") or []
    if len(s) >= 2 and s[0] > 0:
        return (s[-1] / s[0] - 1) * 100
    return d.get("h24")


def refresh(max_coins=25):
    store = load(MARKET, {})
    now = time.time()
    todo = []
    for c in reversed(coins()):
        m = c.get("mint", "")
        if not m:
            continue
        old = store.get(m, {})
        age_h = (now - time.mktime(time.strptime(c["created"], "%Y-%m-%d %H:%M:%S"))) / 3600
        stale = now - old.get("ts", 0)
        if age_h < 72 or stale > 6 * 3600:
            todo.append(c)
    for c in todo[:max_coins]:
        m = c["mint"]
        try:
            if m.startswith("DRYRUN"):
                if not config.DRY_RUN:
                    continue
                d = _demo(m)
            else:
                try:
                    d = _gecko(m)
                except Exception:
                    time.sleep(2.2)
                    d = _dex(m)
            d["change"] = _change(d)
            d["ts"] = now
            store[m] = d
            time.sleep(2.2)
        except Exception as ex:
            log(f"koersdata mislukt voor {c['ticker']}: {type(ex).__name__}")
    save(MARKET, store)
    return store


def get():
    return load(MARKET, {})
