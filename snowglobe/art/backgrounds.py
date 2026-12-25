"""Prepares the forest backgrounds, the sleigh sprite and the list of fairy-light positions.

Usage: backgrounds.py WORKDIR ASSETDIR   (WORKDIR: bg_land.png bg_port.png sleigh.png, and stars.txt written by globe.py)
"""
import sys
import cv2
import numpy as np
from PIL import Image

W, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2].rstrip("/") + "/"

# Bulbs on the two trees inside the globe, in pixels of the original photo (globe.py crops 0,196 1364x1812).
GLOBE_BULBS = [(382, 480), (338, 560), (366, 606), (300, 640), (345, 700), (262, 735), (318, 775), (252, 868), (292, 850),
               (268, 935), (345, 905), (312, 1008), (240, 1010), (370, 1010), (268, 1085), (330, 1105),
               (225, 1150), (300, 1180), (355, 1195), (1052, 690), (1040, 770), (1085, 800), (1050, 870),
               (1100, 905), (1062, 965), (1125, 985), (1040, 1040), (1095, 1070), (1140, 1110), (1030, 1130), (1085, 1165)]


def fit(im, w, h):
    s = max(w / im.shape[1], h / im.shape[0])
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    y, x = (im.shape[0] - h) // 2, (im.shape[1] - w) // 2
    return im[y:y + h, x:x + w]


def grade(im):
    """Lifts the shadows and adds a little colour: bright, without glare."""
    f = im.astype("f4") / 255
    f = f ** .86
    grey = f.mean(2, keepdims=True)
    f = grey + (f - grey) * 1.14
    return (np.minimum(f, .90 + (f - .90) * .35).clip(0, 1) * 255).round().astype("u1")


def bulbs(im, limit):
    """Finds warm bright points: the painted fairy lights."""
    f = im.astype("f4")
    warm = f[..., 2] * .6 + f[..., 1] * .4 - f[..., 0] * .55
    peak = cv2.GaussianBlur(warm, (0, 0), 2.5) - cv2.GaussianBlur(warm, (0, 0), 14)
    out = []
    while len(out) < limit:
        _, v, _, (x, y) = cv2.minMaxLoc(peak)
        if v < 26:
            break
        out.append((x / im.shape[1], y / im.shape[0]))
        cv2.circle(peak, (x, y), 26, -999, -1)
    return out


def main():
    lines = []
    for name, size in (("land", (1920, 1080)), ("port", (1080, 1920))):
        im = grade(fit(cv2.imread(W + f"bg_{name}.png"), *size))
        Image.fromarray(im[..., ::-1]).save(OUT + f"bg_{name}.webp", quality=93, method=6)
        found = bulbs(im, 90)
        print(name, len(found), "lights")
        lines += [f"{name} {x:.4f} {y:.4f}" for x, y in found]
    lines += [f"globe {x / 1364:.4f} {(y - 196) / 1812:.4f}" for x, y in GLOBE_BULBS]
    open(OUT + "lights.txt", "w").write("\n".join(lines) + "\n" + open(W + "stars.txt").read())

    s = 255 - cv2.imread(W + "sleigh.png", 0)
    ys, xs = np.where(s > 128)
    s = s[ys.min() - 8:ys.max() + 8, xs.min() - 8:xs.max() + 8]
    s = cv2.resize(s, (900, round(900 * s.shape[0] / s.shape[1])), interpolation=cv2.INTER_AREA)
    a = ((s.astype("f4") - 40) / 175).clip(0, 1) * 255
    Image.fromarray(np.dstack([np.full_like(s, 255)] * 3 + [a.round().astype("u1")])).save(
        OUT + "sleigh.webp", lossless=True, exact=True)
    print("sleigh", s.shape)


if __name__ == "__main__":
    main()
