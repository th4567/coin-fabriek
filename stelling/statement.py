"""Dagelijkse stelling over wat NU in het nieuws is: politiek en economie. Bronnen: BBC, NPR, The Guardian, CNBC (RSS, geen account).
De bot zoekt de actuele kop die het best bij een bekend debat past en kiest daar een stelling bij. Geen actueel nieuws = geen stelling."""
import json, re, time, datetime, email.utils, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import requests
import config
from store import log, load, save, DATA

FEEDS = [
    ("BBC", "https://feeds.bbci.co.uk/news/business/rss.xml"), ("BBC", "https://feeds.bbci.co.uk/news/politics/rss.xml"),
    ("BBC", "https://feeds.bbci.co.uk/news/world/rss.xml"), ("NPR", "https://feeds.npr.org/1006/rss.xml"),
    ("NPR", "https://feeds.npr.org/1014/rss.xml"), ("The Guardian", "https://www.theguardian.com/business/rss"),
    ("The Guardian", "https://www.theguardian.com/politics/rss"), ("CNBC", "https://www.cnbc.com/id/20910258/device/rss/rss.html"),
]
MAX_AGE_H = 48
RECENT = DATA / "statements_used.json"

# (onderwerp, trefwoorden in de kop, stellingen)
TOPICS = [
    ("tariffs", ["tariff", "tariffs", "trade war", "trade deal", "import duties"],
     ["Tariffs protect jobs more than they hurt prices.", "Tariffs do more harm than good.", "Trade wars have no winners."]),
    ("rates", ["interest rate", "interest rates", "rate cut", "rate hike", "federal reserve", "the fed", "bank of england", "central bank", "ecb", "mortgage rates"],
     ["Central banks should cut interest rates now.", "Central banks keep interest rates too high for too long.", "Cutting rates now would bring inflation back."]),
    ("inflation", ["inflation", "cost of living", "grocery prices", "energy bills", "price rises", "prices rise"],
     ["Inflation hurts normal people more than governments admit.", "Governments cause most inflation by spending too much.", "Price controls would fix the cost of living."]),
    ("taxes", ["tax", "taxes", "budget", "wealth tax", "chancellor", "tax cuts", "tax rises"],
     ["Billionaires should pay a lot more tax.", "Lower taxes make a country richer.", "Taxing the rich hurts everyone."]),
    ("wages", ["minimum wage", "living wage", "pay rise", "strike", "strikes", "union", "unions"],
     ["The minimum wage should be much higher.", "Raising the minimum wage costs jobs.", "Strikes do more harm than good."]),
    ("housing", ["housing", "rent", "rents", "house prices", "landlord", "landlords", "homes"],
     ["Rents should be capped.", "Governments should build far more homes, whatever the cost.", "Young people can't afford homes because of bad government policy."]),
    ("immigration", ["immigration", "migrants", "migrant", "asylum", "border", "visa", "visas"],
     ["Immigration is good for the economy.", "Borders should be much tougher.", "Rich countries need more immigration to pay for pensions."]),
    ("ukraine", ["ukraine", "russia", "sanctions", "nato", "kremlin"],
     ["Sanctions on Russia should stay in place.", "Aid to Ukraine should continue.", "Europe should spend a lot more on defence."]),
    ("china", ["china", "taiwan", "beijing", "xi jinping"],
     ["China is the biggest economic threat to the West.", "The West should trade more with China, not less.", "Chinese tech companies should be kept out of Western markets."]),
    ("ai", ["artificial intelligence", "ai", "chatgpt", "openai", "automation", "robots"],
     ["AI will take more jobs than it creates.", "AI needs strict government regulation.", "AI will make most people richer."]),
    ("bigtech", ["big tech", "antitrust", "apple", "google", "meta", "amazon", "microsoft", "monopoly", "nvidia"],
     ["Big tech companies should be broken up.", "Big tech is too powerful for any government.", "Tech giants pay far too little tax."]),
    ("socialmedia", ["social media", "tiktok", "under-16s", "online safety", "instagram"],
     ["Social media should be banned for under-16s.", "TikTok should be banned.", "Governments should not police what people say online."]),
    ("crypto", ["crypto", "bitcoin", "stablecoin", "stablecoins", "digital assets"],
     ["Governments should regulate crypto less.", "Crypto is mostly gambling.", "Every country should hold bitcoin in its reserves."]),
    ("energy", ["oil", "gas prices", "energy", "net zero", "climate", "renewable", "renewables", "wind farm", "petrol", "opec"],
     ["Net zero targets are moving too fast.", "Governments should drill far more oil and gas.", "Renewables will make energy cheaper."]),
    ("evs", ["electric vehicle", "electric vehicles", "electric car", "electric cars", "ev", "evs"],
     ["Petrol cars should be banned sooner.", "Electric cars are not ready for most people.", "Governments should stop subsidising electric cars."]),
    ("health", ["nhs", "healthcare", "health service", "hospital", "hospitals", "medicare", "medicaid", "drug prices"],
     ["Healthcare should be free for everyone.", "Private companies should play a bigger role in healthcare.", "Drug prices should be capped by law."]),
    ("debt", ["national debt", "deficit", "government spending", "shutdown", "debt ceiling", "borrowing", "public spending"],
     ["Governments spend far too much money.", "Government debt is the biggest risk to the economy.", "Cutting public spending does more harm than good."]),
    ("stocks", ["stock market", "stocks", "wall street", "nasdaq", "ftse", "bubble", "recession", "sell-off", "shares"],
     ["The stock market is in a bubble.", "A recession is coming.", "The stock market will keep going up."]),
    ("pensions", ["pension", "pensions", "retirement age", "state pension", "social security"],
     ["The retirement age should go up.", "Pensions are the next big crisis.", "Pensions should be paid for with higher taxes."]),
    ("work", ["basic income", "four-day week", "4-day week", "working from home", "remote work", "return to office"],
     ["Everyone should get a universal basic income.", "A four-day work week should be the norm.", "Remote work is here to stay."]),
    ("students", ["student loan", "student loans", "student debt", "tuition", "university fees"],
     ["Student debt should be cancelled.", "University is no longer worth the cost."]),
    ("democracy", ["election", "elections", "voting age", "term limits", "voters", "ballot"],
     ["Voting should be compulsory.", "Politicians should have term limits.", "The voting age should be 16."]),
    ("billionaires", ["billionaire", "billionaires", "musk", "bezos", "richest"],
     ["Billionaires should not exist.", "Billionaires create more value than they take.", "Billionaires deserve every dollar they have."]),
    ("banks", ["bank", "banks", "banking", "lender", "lenders"],
     ["Big banks should be broken up.", "Banks should pay more tax."]),
    ("gold", ["gold price", "gold", "silver"],
     ["Gold is a better store of value than money.", "Central banks should hold more gold."]),
]
HOT = ["ban", "slams", "backlash", "debate", "protest", "crisis", "sanction", "tariff", "scandal", "clash", "cuts", "hike", "lawsuit", "plan",
       "warns", "row", "fury", "surge", "plunge", "record", "deal", "vote"]


def _fetch(feed):
    src, url = feed
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        r.raise_for_status()
        root = ET.fromstring(r.content)
    except Exception as ex:
        log(f"nieuwsbron {src} faalde: {type(ex).__name__}")
        return []
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        when = it.findtext("pubDate")
        try:
            age = (time.time() - email.utils.parsedate_to_datetime(when).timestamp()) / 3600
        except Exception:
            age = 0
        if title and 0 <= age <= MAX_AGE_H:
            out.append({"headline": title, "source": src, "age": age})
    return out


def headlines():
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(_fetch, FEEDS))
    return [h for r in res for h in r]


def _match(headline):
    low = headline.lower()
    best = None
    for name, kws, sts in TOPICS:
        n = sum(1 for k in kws if re.search(r"(?<![a-z])" + re.escape(k) + r"(?![a-z])", low))
        if n and (best is None or n > best[0]):
            best = (n, name, sts)
    return best


def pick(heads, used):
    """Geeft de beste (actuele kop, onderwerp, stelling)."""
    scored = []
    for h in heads:
        m = _match(h["headline"])
        if not m:
            continue
        free = [s for s in m[2] if s not in used]
        if not free:
            continue
        s = m[0] * 10 + sum(3 for w in HOT if w in h["headline"].lower()) - h["age"] / 6
        s += 4 if h["source"] == "BBC" else 0
        scored.append((s, h, m[1], free[0]))
    if not scored:
        return None
    scored.sort(key=lambda x: x[0], reverse=True)
    return scored[0][1], scored[0][2], scored[0][3]


def _llm(headline):
    r = requests.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01",
                      "content-type": "application/json"}, json={"model": config.ANTHROPIC_MODEL, "max_tokens": 200,
                      "system": "Write ONE short, punchy statement (max 90 characters) about the political or economic debate behind this news headline, "
                                "phrased as an opinion people can agree or disagree with. No slurs, no attacks on groups of people, no calls for violence, no invented facts; "
                                'if Donald Trump is involved stay neutral. Reply ONLY with JSON: {"statement": "..."}',
                      "messages": [{"role": "user", "content": f"Headline: {headline}"}]}, timeout=40)
    r.raise_for_status()
    txt = "".join(b.get("text", "") for b in r.json()["content"])
    return json.loads(re.search(r"\{.*\}", txt, re.S).group(0))["statement"].strip()[:110]


def make_statement():
    used = set(load(RECENT, []))
    heads = headlines()
    chosen = pick(heads, used)
    if not chosen and used:  # alle stellingen gehad: opnieuw beginnen
        save(RECENT, [])
        chosen = pick(heads, set())
    if not chosen:
        raise RuntimeError("geen actueel politiek/economisch nieuws gevonden (internet of nieuwsbronnen niet bereikbaar)")
    h, topic, st = chosen
    if config.ANTHROPIC_API_KEY:
        try:
            st = _llm(h["headline"])
        except Exception as ex:
            log(f"LLM faalde ({type(ex).__name__}); gebruik vaste stelling")
    save(RECENT, (list(used) + [st])[-200:])
    return {"headline": h["headline"], "source": h["source"], "topic": topic, "statement": st}
