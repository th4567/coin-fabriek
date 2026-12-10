"""Zoekt onderwerpen: Google Trends (meerdere grote landen) + Google News. Geen Reddit."""
import re, time, urllib.parse, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from store import log, used_topics

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
GEOS = ["US", "GB", "DE", "FR", "IN", "BR", "JP", "CA"]  # grote landen
BOOST = {  # woorden die het bij memecoin-handelaren goed doen
    "bitcoin": 40, "crypto": 35, "solana": 35, "ethereum": 25, "elon": 40, "musk": 40, "trump": 35, "tesla": 30,
    "nvidia": 30, "fed": 25, "tariff": 30, "inflation": 20, "ai": 15, "doge": 40, "pepe": 30, "binance": 25,
    "coinbase": 25, "sec": 15, "china": 20, "billionaire": 25, "lamborghini": 20, "ferrari": 15, "jet": 15,
}
SEEDS = ["Bitcoin ETF", "Tesla Robotaxi", "Nvidia Earnings", "Fed Rate Cut", "Tariff War", "Elon Musk", "Solana", "Billionaire Jet"]


def _get(url, timeout=8):
    r = requests.get(url, headers=UA, timeout=timeout)
    r.raise_for_status()
    return ET.fromstring(r.content)


def _traffic(txt):
    m = re.match(r"([\d.,]+)\s*([KkMm]?)", (txt or "").replace("+", "").strip())
    if not m:
        return 0
    n = float(m.group(1).replace(",", ""))
    return n * {"": 1, "k": 1e3, "m": 1e6}[m.group(2).lower()]


def google_trends(geo):
    root = _get(f"https://trends.google.com/trending/rss?geo={geo}")
    out = []
    for it in root.iter("item"):
        title, traffic = None, 0
        for ch in it:
            tag = ch.tag.split("}")[-1]
            if tag == "title":
                title = (ch.text or "").strip()
            elif tag == "approx_traffic":
                traffic = _traffic(ch.text)
        if title:
            out.append({"topic": title, "traffic": traffic, "source": f"trends-{geo}"})
    return out


def google_news(query, limit=15):
    q = urllib.parse.quote(query)
    root = _get(f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en")
    out = []
    for it in list(root.iter("item"))[:limit]:
        t = (it.findtext("title") or "").rsplit(" - ", 1)[0].strip()
        if t:
            out.append({"topic": t, "traffic": 0, "source": "news", "query": query})
    return out


def _score(c):
    t = c["topic"].lower()
    s = min(c.get("traffic", 0) / 5000, 60)
    s += sum(v for k, v in BOOST.items() if k in t)
    n = len(t.split())
    if 1 <= n <= 3:  # korte namen werken beter als coin
        s += 15
    elif n > 6:
        s -= 8 * (n - 6)
    return s


def candidates(max_seconds=20):
    """Alle kandidaten van dit moment, beste eerst. Valt terug op vaste onderwerpen zonder internet."""
    jobs = [(google_trends, g) for g in GEOS] + [(google_news, q) for q in ("crypto memecoin", "billionaire luxury", "stock market rally")]
    found = []
    with ThreadPoolExecutor(8) as ex:
        futs = [ex.submit(f, a) for f, a in jobs]
        try:
            for fu in as_completed(futs, timeout=max_seconds):
                try:
                    found += fu.result()
                except Exception as e:
                    log(f"trendbron faalde: {type(e).__name__}")
        except Exception:
            log("trendbronnen te traag; ga door met wat er is")
    if not found:
        log("geen internet/bronnen; gebruik vaste onderwerpen")
        found = [{"topic": s, "traffic": 0, "source": "seed"} for s in SEEDS]
    used = used_topics()
    seen, uniq = set(), []
    for c in found:
        k = c["topic"].lower()
        if k in used or k in seen:
            continue
        seen.add(k)
        c["score"] = _score(c)
        uniq.append(c)
    uniq.sort(key=lambda c: c["score"], reverse=True)
    return uniq


def best():
    c = candidates()
    return c[0] if c else None
