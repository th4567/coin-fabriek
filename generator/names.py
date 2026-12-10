"""Bedenkt coin-namen over larpen: doen alsof je succesvol bent (de TikTok-definitie van succes faken).
Voorbeelden: "larp it till you make it" (ticker LITYMI), Larp, l@rp, Iarp, larp now cry later. Geen onderwerpen als bitcoin."""
import json, random, re
import requests
import config
from store import coins

PHRASES = [
    "larp it till you make it", "larp till you make it", "larp now cry later", "larp responsibly", "larp harder",
    "larp or nothing", "larp for the gram", "larp the dream", "larp like a billionaire", "never stop larping",
    "larp till its real", "larp on a budget", "fake it larp it", "larp the lifestyle", "just larp it", "larp till i make it",
    "rented lambo real dreams", "borrowed jet same flex", "dont tell them its rented", "the flex is rented", "larp your way up",
    "larp until they believe it", "larping is a lifestyle", "larp like nobody is checking", "larp now pay later",
    "fake rolex real hustle", "larp to the moon", "i larp therefore i am", "keep larping", "larp for rent", "full time larper",
    "certified larper", "professional larper", "larp academy", "larp szn", "larp mode on", "larp king", "larp god", "larp gang",
    "larp or die", "larp it up", "larp big", "lets larp", "pls larp", "larp life", "larp fam", "super larp", "mega larp",
]
SINGLE = ["larp", "Larp", "LARP", "l@rp", "L@rp", "L@RP", "Iarp", "IARP", "l4rp", "larp larp", "larp larp larp", "L@rp L@rp", "larp.", "larp!"]
BRAND = ["limitlesslarp", "limitleslarp", "l1mitlesslarp", "limitl3sslarp"]
LEET = {"a": ["@", "4"], "l": ["I"], "i": ["1"], "e": ["3"], "o": ["0"]}
TICK_MAP = str.maketrans({"@": "a", "4": "a", "0": "o", "3": "e", "1": "i"})


def _mutate(name):
    """Soms een leet-spelling in het woord 'larp' (l@rp, Iarp, l4rp)."""
    if "larp" not in name.lower() or random.random() > 0.35:
        return name
    pick = random.choice(["@", "4", "I"])
    i = name.lower().find("larp")
    if pick == "I":
        return name[:i] + "I" + name[i + 1:]
    return name[: i + 1] + pick + name[i + 2:]


def _style(name):
    r = random.random()
    if r < 0.55:
        return name
    if r < 0.8:
        return name.capitalize()
    return name.title() if len(name.split()) > 1 else name.upper()


def _llm(taken):
    r = requests.post("https://api.anthropic.com/v1/messages", headers={"x-api-key": config.ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01",
                      "content-type": "application/json"}, json={"model": config.ANTHROPIC_MODEL, "max_tokens": 120,
                      "system": "Invent ONE memecoin name about 'larping': pretending to be rich/successful for TikTok and Instagram (faking success). "
                                "Max 28 characters. It must contain the word larp (or a leet spelling such as l@rp, Iarp, l4rp). It can be a short phrase with the "
                                "feel of 'larp it till you make it'. No crypto, tech, politician or news words. Not generic. Never reuse: " + ", ".join(sorted(taken)[-60:]) +
                                '. Reply ONLY with JSON: {"name": "..."}',
                      "messages": [{"role": "user", "content": "New name please"}]}, timeout=30)
    r.raise_for_status()
    txt = "".join(b.get("text", "") for b in r.json()["content"])
    name = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))["name"].strip()
    if not (3 <= len(name) <= 28) or not re.search(r"larp|l@rp|l4rp|iarp|1arp", name, re.I):
        raise ValueError("naam voldoet niet")
    return name


def make_name(topic=""):
    taken = {c["name"].lower() for c in coins()}
    if config.ANTHROPIC_API_KEY:
        try:
            n = _llm(taken)
            if n.lower() not in taken:
                return n
        except Exception:
            pass
    for _ in range(60):
        r = random.random()
        base = random.choice(PHRASES) if r < 0.6 else (random.choice(SINGLE) if r < 0.9 else random.choice(BRAND))
        name = _style(_mutate(base))[:32]
        if name.lower() not in taken:
            return name
    return _style(random.choice(PHRASES))[:32]  # alles al gebruikt: herhalen mag


def ticker_for(name):
    """Afkorting die bij de naam past: 'larp it till you make it' -> LITYMI; 'l@rp' -> LARP."""
    clean = re.sub(r"[^a-z0-9 ]", "", name.lower().translate(TICK_MAP)).strip()
    words = clean.split()
    if not words:
        return "LARP"
    if len(words) == 1:
        w = words[0]
        return (w if len(w) <= 10 else re.sub(r"(?<=.)[aeiou]", "", w)[:10]).upper()
    if len(set(words)) == 1:
        return (words[0].upper() + str(len(words)))[:10]
    joined = "".join(words)
    if len(joined) <= 10:
        return joined.upper()
    t = "".join(w[0] for w in words)
    if len(t) < 4:
        t = "".join(w[:2] for w in words)
    return t.upper()[:10]
