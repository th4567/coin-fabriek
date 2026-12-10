"""Maakt de achtergrondfoto's scherper: ruis weg, 2x vergroten, verscherpen, lichte filmkorrel en kleurcorrectie.
Gebruik:  python enhance_backgrounds.py   (heeft opencv-python en numpy nodig: pip install opencv-python numpy)
Bronnen staan in website/img/bron/ ; de resultaten komen in website/img/."""
import pathlib, cv2, numpy as np

IMG = pathlib.Path(__file__).parent / "website" / "img"
SRC = IMG / "bron"


def enhance(path, out):
    im = cv2.imread(str(path))
    im = cv2.fastNlMeansDenoisingColored(im, None, 4, 4, 7, 21)           # blokjes/ruis van video-screenshots
    im = cv2.resize(im, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
    blur = cv2.GaussianBlur(im, (0, 0), 2.2)
    im = cv2.addWeighted(im, 1.55, blur, -0.55, 0)                        # scherper
    f = im.astype(np.float32) / 255
    f = np.clip((f - .5) * 1.06 + .5, 0, 1)                               # iets meer contrast
    hsv = cv2.cvtColor((f * 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.08, 0, 255)                     # iets meer kleur
    f = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32) / 255
    f += np.random.default_rng(1).normal(0, .012, f.shape).astype(np.float32)  # fijne korrel tegen banding
    cv2.imwrite(str(out), (np.clip(f, 0, 1) * 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == "__main__":
    for p in sorted(SRC.glob("bg-*.jpg")):
        enhance(p, IMG / p.name)
        print("klaar:", p.name)
