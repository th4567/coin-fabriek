"""Maakt eenmalig de duim-omhoog (groen) en duim-omlaag (rood) afbeeldingen."""
from PIL import Image, ImageDraw, ImageOps
from config import IMAGES


def _thumb(bg):
    S = 1000
    im = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(im)
    w = (255, 255, 255)
    d.rounded_rectangle([170, 470, 310, 830], 24, fill=w)            # manchet
    d.rounded_rectangle([335, 440, 830, 840], 70, fill=w)             # hand
    d.rounded_rectangle([335, 190, 500, 560], 80, fill=w)             # duim
    for y in (570, 660, 745):                                         # vingers
        d.line([560, y, 830, y], fill=bg, width=10)
    return im


def make_all():
    up, down = IMAGES / "agree.png", IMAGES / "disagree.png"
    if not up.exists():
        _thumb((24, 160, 84)).save(up)
    if not down.exists():
        ImageOps.flip(_thumb((200, 36, 48))).save(down)
    return up, down
