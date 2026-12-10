import time, uuid
import config
from generator import images, names


def new_id():
    return time.strftime("%y%m%d%H%M") + uuid.uuid4().hex[:3]


def describe(line):
    """Beschrijving van de coin op Pump.fun."""
    return line if line == config.BRAND else f"{line} | by {config.BRAND}"[:400]


def make_coin(topic, kind="coin", caption=None, name=None, ticker=None, photo=True):
    """Bouwt de coin (naam, ticker, beschrijving, afbeelding). Lanceren gebeurt apart.
    Op de foto staat altijd alleen het merk (limitlesslarp) in Snapchat-stijl. 'caption' is alleen de beschrijving (bijv. de stelling)."""
    name = (name or names.make_name(topic))[:32].strip()
    ticker = (ticker or names.ticker_for(name))[:10]
    cid = new_id()
    caption = caption or config.BRAND
    img_path = config.IMAGES / f"{cid}.jpg"
    source = "-"
    if photo:
        im, source = images.find_photo(topic)
        images.save_coin_image(images.snap_caption(im, config.BRAND), img_path)
    return {
        "id": cid, "kind": kind, "topic": topic, "name": name, "ticker": ticker, "caption": caption,
        "description": describe(caption),
        "image": img_path.name if photo else None, "photo_source": source,
        "created": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
