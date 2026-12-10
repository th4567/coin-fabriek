"""Zoekt echte, scherpe foto's in jouw stijl (geld, auto's, horloges, jets, jachten, helikopters). Geen AI.
Volgorde: Pexels/Unsplash (alleen met key) -> Openverse en Wikimedia (zonder account) -> jouw voorbeeldmap.
Alles samen binnen IMAGE_SEARCH_SECONDS. Op de foto komt precies een tekst: het merk, een keer, in het midden."""
import io, random, time
import requests
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
import config
from store import load, save, log, DATA

UA = {"User-Agent": "limitlesslarp-coinbot/1.0 (https://github.com/th456)"}
STYLE_QUERIES = [
    "stack of cash money", "counting cash money", "lamborghini night", "rolls royce night", "bugatti night",
    "supercar night city", "luxury watch diamonds", "rolex gold watch", "private jet tarmac", "private jet interior",
    "luxury yacht marina", "superyacht", "helicopter flying", "mclaren supercar", "diamond jewelry bracelet",
]
SEEN = DATA / "used_images.json"
MIN_SIDE = 900  # kleinere foto's zijn te onscherp voor een coin


def _deadline(sec):
    t = time.time() + sec
    return lambda: time.time() > t


def _download(url, timeout=10):
    r = requests.get(url, headers=UA, timeout=timeout)
    r.raise_for_status()
    im = Image.open(io.BytesIO(r.content)).convert("RGB")
    if min(im.size) < MIN_SIDE:
        raise ValueError("te klein")
    return im


def _pexels(q):
    if not config.PEXELS_API_KEY:
        return []
    r = requests.get("https://api.pexels.com/v1/search", params={"query": q, "orientation": "square", "per_page": 15},
                     headers={"Authorization": config.PEXELS_API_KEY}, timeout=8)
    return [p["src"]["large2x"] for p in r.json().get("photos", [])]


def _unsplash(q):
    if not config.UNSPLASH_KEY:
        return []
    r = requests.get("https://api.unsplash.com/search/photos", params={"query": q, "per_page": 15, "client_id": config.UNSPLASH_KEY}, timeout=8)
    return [p["urls"]["regular"] for p in r.json().get("results", [])]


def _openverse(q):  # geen account nodig; alleen vrij te gebruiken (Creative Commons) foto's
    r = requests.get("https://api.openverse.org/v1/images/", params={"q": q, "page_size": 20, "license_type": "commercial", "size": "large",
                     "category": "photograph"}, headers=UA, timeout=10)
    return [x["url"] for x in r.json().get("results", []) if x.get("url")]


def _wikimedia(q):
    r = requests.get("https://commons.wikimedia.org/w/api.php", params={
        "action": "query", "generator": "search", "gsrnamespace": 6, "gsrsearch": q, "gsrlimit": 15,
        "prop": "imageinfo", "iiprop": "url|mime", "iiurlwidth": 1600, "format": "json"}, headers=UA, timeout=8)
    pages = (r.json().get("query") or {}).get("pages", {}).values()
    return [p["imageinfo"][0].get("thumburl") or p["imageinfo"][0]["url"] for p in pages
            if p.get("imageinfo") and p["imageinfo"][0].get("mime") == "image/jpeg"]


SOURCES = [("pexels", _pexels), ("unsplash", _unsplash), ("openverse", _openverse), ("wikimedia", _wikimedia)]


def _examples():
    return sorted(config.EXAMPLES.glob("*.jpg"))


def find_photo(topic_hint=""):
    """Geeft (PIL-image, bron) terug."""
    seen = set(load(SEEN, []))
    ex = _examples()
    if ex and random.random() < config.EXAMPLE_CHANCE:  # jouw eigen voorbeelden, om de beurt
        fresh = [p for p in ex if f"voorbeeld:{p.name}" not in seen] or ex
        if fresh is ex:
            seen = {s for s in seen if not s.startswith("voorbeeld:")}
        p = random.choice(fresh)
        seen.add(f"voorbeeld:{p.name}")
        save(SEEN, list(seen)[-1500:])
        return Image.open(p).convert("RGB"), f"voorbeeld:{p.name}"
    expired = _deadline(config.IMAGE_SEARCH_SECONDS)
    q = random.choice(STYLE_QUERIES)
    for name, fn in SOURCES:
        if expired():
            break
        try:
            urls = [u for u in fn(q) if u not in seen]
            random.shuffle(urls)
            for u in urls[:4]:
                if expired():
                    break
                try:
                    im = _download(u)
                except Exception:
                    continue
                seen.add(u)
                save(SEEN, list(seen)[-1500:])
                return im, f"{name}:{u}"
        except Exception as e:
            log(f"foto-bron {name} faalde ({type(e).__name__})")
    if not ex:
        raise RuntimeError("geen foto gevonden en voorbeeldmap is leeg")
    p = random.choice(ex)
    return Image.open(p).convert("RGB"), f"voorbeeld:{p.name}"


def _font(size):
    for f in ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def snap_caption(im, text, size=1000):
    """Vierkant maken, scherper maken en EEN keer de tekst exact in het midden (Snapchat-balk).
    De letters zijn zo groot als kan (90% van de breedte), met rand, zodat hij ook als klein plaatje leesbaar blijft."""
    im = ImageOps.fit(im, (size, size), method=Image.LANCZOS, centering=(0.5, 0.45))
    im = im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=60, threshold=3))
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    fs = 260
    while fs > 40:
        font = _font(fs)
        if d.textlength(text, font=font) <= size * 0.90:
            break
        fs -= 4
    bar = int(fs * 1.55)
    y0 = (size - bar) // 2                                   # balk exact in het midden
    d.rectangle([0, y0, size, y0 + bar], fill=(0, 0, 0, 175))
    d.text((size / 2, size / 2), text, font=font, fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=max(2, fs // 30), stroke_fill=(0, 0, 0, 255))
    return Image.alpha_composite(im.convert("RGBA"), over).convert("RGB")


def save_coin_image(im, path):
    im.save(path, quality=95, subsampling=0, optimize=True)
