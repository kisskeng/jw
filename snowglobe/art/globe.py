"""Cuts the snow globe out of the photo and prepares the textures.

The children's pixels are copied through unchanged. Only the lettering on the globe's base is replaced.
Usage: globe.py WORKDIR ASSETDIR   (WORKDIR: photo.jpg kids.png font.ttf bg_land.png bg_port.png sleigh.png)
"""
import sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, OUT = sys.argv[1].rstrip("/") + "/", sys.argv[2].rstrip("/") + "/"
X0, Y0, GW, GH = 0, 196, 1364, 1812          # crop of the photo that holds the globe
TW, TH = 1088, 1445                          # texture size (portrait shows it about 1:1)
GLASS = [(715, 212), (500, 224), (330, 280), (200, 368), (110, 478), (45, 585), (13, 700), (6, 850),
         (6, 1000), (22, 1170), (60, 1300), (112, 1398), (170, 1466)]
GLASS_R = [(1250, 1412), (1262, 1385), (1315, 1280), (1348, 1150), (1359, 1000), (1359, 850), (1355, 700),
           (1326, 565), (1266, 445), (1180, 345), (1050, 260), (900, 222)]
BASE = [(174, 1470), (134, 1512), (106, 1580), (95, 1680), (112, 1772), (170, 1855), (280, 1932), (450, 1974),
        (640, 1991), (830, 1987), (1000, 1957), (1160, 1887), (1257, 1803), (1309, 1710), (1323, 1600),
        (1305, 1495), (1250, 1412)]
# upper edge of the wooden base, seen through the glass
LIP = [(1250, 1412), (1190, 1475), (1090, 1545), (950, 1605), (790, 1636), (640, 1640), (480, 1620), (330, 1570),
       (230, 1515), (170, 1466)]


def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def spline(p, closed=False):
    """Centripetal-ish Catmull-Rom through the points."""
    p = np.array(p, "f8")
    q = np.vstack([p[-1], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[:1] if closed else p[-1:])
    return np.vstack(out)


def fill(shape, *curves):
    m = np.zeros(shape, "u1")
    cv2.fillPoly(m, [np.round(np.vstack(curves) * 16).astype("i4")], 255, cv2.LINE_AA, 4)
    return m.astype("f4") / 255


def heal(img, hole):
    """Fills `hole` by smooth diffusion: the painted base has no texture to copy."""
    lo = img.astype("f4").copy()
    hole = hole > 0
    levels = [(lo, hole)]
    while min(levels[-1][0].shape[:2]) > 12:
        a, h = levels[-1]
        w = (~h).astype("f4")[..., None]
        s = (a.shape[1] // 2, a.shape[0] // 2)
        ws = cv2.resize(w, s, interpolation=cv2.INTER_AREA)
        c = cv2.resize(a * w, s, interpolation=cv2.INTER_AREA) / np.maximum(ws, 1e-3)[..., None]
        levels.append((c, ws < .02))
    cur = levels[-1][0]
    for a, h in reversed(levels[:-1]):
        up = cv2.resize(cur, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)
        cur = np.where(h[..., None], up, a)
        for _ in range(12):
            cur = np.where(h[..., None], cv2.blur(cur, (3, 3)), cur)
    return cur


def lettering(shape):
    """'Merry Christmas' bent along the base, as premultiplied BGRA."""
    text, size = "Merry Christmas", 172
    font = ImageFont.truetype(W + "font.ttf", size)
    curve = np.polyfit([250, 690, 1150], [1790, 1868, 1735], 2)
    total = font.getlength(text)
    x = 690 - total / 2 * .985
    lay = Image.new("L", (shape[1], shape[0]))
    for i, ch in enumerate(text):
        adv = font.getlength(text[:i + 1]) - font.getlength(text[:i])
        cx = x + adv / 2
        ang = -np.degrees(np.arctan(np.polyval(np.polyder(curve), cx)))
        g = Image.new("L", (size * 2, size * 2))
        ImageDraw.Draw(g).text((size, int(size * 1.35)), ch, font=font, fill=255, anchor="ms")
        g = g.rotate(ang, Image.BICUBIC, center=(size, int(size * 1.35)))
        lay.paste(255, (int(cx - size), int(np.polyval(curve, cx) - size * 1.35)), g)
        x += adv * np.cos(np.radians(ang))
    m = np.asarray(lay).astype("f4") / 255
    yy = np.mgrid[:shape[0], :shape[1]][0].astype("f4")
    xx = np.arange(shape[1])[None]
    t = np.clip((yy - (np.polyval(curve, xx) - 140)) / 150, 0, 1)[..., None]
    gold = np.array([165, 228, 252]) * (1 - t) + np.array([78, 160, 222]) * t
    shadow = cv2.GaussianBlur(np.roll(m, (5, 3), (0, 1)), (0, 0), 4)
    light = np.clip(m - np.roll(m, (3, 2), (0, 1)), 0, 1)[..., None]
    return m[..., None], gold * (1 - light * .5) + 255 * light * .5, shadow[..., None]


def main():
    im = cv2.imread(W + "photo.jpg").astype("f4")
    kids = cv2.imread(W + "kids.png", 0).astype("f4") / 255
    sh = im.shape[:2]
    glass = fill(sh, spline(GLASS), spline(LIP)[::-1], spline(GLASS_R))
    base = fill(sh, spline(BASE), spline(LIP))
    whole = np.maximum(glass, base)
    whole = cv2.morphologyEx(whole, cv2.MORPH_CLOSE, np.ones((5, 5)))   # no hairline where the two meet

    # the painting is on two walls: hide the corner line in the sky
    seam = np.zeros(sh, "u1")
    cv2.polylines(seam, [np.array([(727, 232), (731, 500), (738, 770)])], False, 255, 11)
    im = cv2.inpaint(im.astype("u1"), seam, 7, cv2.INPAINT_TELEA).astype("f4")

    # 1. lettering
    b, g, r = [im[..., i] for i in range(3)]
    yy, xx = np.mgrid[:sh[0], :sh[1]].astype("f4")
    letters = ((b > 105) & (g > 120)).astype("u1")
    letters[(yy < 1590) | (xx < 200) | (xx > 1195) | (yy > 1935) | (cv2.erode(base, np.ones((31, 31))) < .5)] = 0
    letters = cv2.morphologyEx(letters, cv2.MORPH_OPEN, np.ones((5, 5)))
    letters = cv2.dilate(letters, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23)))
    y0 = 1560
    im[y0:1990] = heal(im[y0:1990], letters[y0:1990])
    rng = np.random.default_rng(3)
    grain = cv2.GaussianBlur(rng.normal(0, 1, sh).astype("f4"), (0, 0), .8) * 3
    im += (grain * (letters > 0))[..., None]
    m, ink, shadow = lettering(sh)
    im = im * (1 - .55 * shadow)
    im = im * (1 - m) + ink * m

    # 2. slightly richer colour on the painting, never on the children
    grey = im.mean(2, keepdims=True)
    vivid = grey + (im - grey) * 1.10
    im = np.where(kids[..., None] > 0, im * kids[..., None] + vivid * (1 - kids[..., None]), vivid)

    # 3. thin glass rim so the cut edge reads as glass
    d = cv2.distanceTransform((whole > .5).astype("u1"), cv2.DIST_L2, 5)
    rim = np.exp(-((d - 5) / 4.5) ** 2) * (yy < 1470) * (.35 + .5 * smooth(yy, 900, 230))
    im += rim[..., None] * np.array([235, 225, 205])
    alpha = cv2.GaussianBlur(whole, (0, 0), 1.1)
    alpha = smooth(alpha, .25, 1)

    crop = (slice(Y0, Y0 + GH), slice(X0, X0 + GW))
    rgba = np.dstack([im.clip(0, 255) * alpha[..., None], alpha * 255])[crop]
    rgba = cv2.resize(rgba, (TW, TH), interpolation=cv2.INTER_AREA)
    a = np.maximum(rgba[..., 3:] / 255, 1e-3)          # Android expects straight alpha in files
    rgba = np.dstack([(rgba[..., :3] / a).clip(0, 255), rgba[..., 3:]])
    Image.fromarray(cv2.cvtColor(rgba.round().astype("u1"), cv2.COLOR_BGRA2RGBA)).save(
        OUT + "globe.webp", quality=95, method=6, exact=True)

    # masks: R = children, G = open sky, B = inside of the glass
    hsv = cv2.cvtColor(im.clip(0, 255).astype("u1"), cv2.COLOR_BGR2HSV)
    sky = smooth(yy, 830, 520) * cv2.erode(glass, np.ones((25, 25)))
    dark = (hsv[..., 2] < 95) & (hsv[..., 0] < 100)
    tree_l = fill(sh, np.array([(392, 440), (420, 640), (440, 900), (180, 900), (215, 740), (300, 560)]))
    tree_c = fill(sh, np.array([(578, 565), (680, 830), (470, 830)]))
    tree_r = fill(sh, np.array([(1040, 610), (1130, 880), (1010, 880)]))
    sky = sky * (1 - np.maximum(np.maximum(tree_l, tree_c), tree_r))
    sky[dark & (yy > 700)] *= .3
    mask = np.dstack([cv2.GaussianBlur(cv2.erode(glass, np.ones((9, 9))), (0, 0), 3),
                      cv2.GaussianBlur(sky, (0, 0), 14), cv2.GaussianBlur(kids, (0, 0), 1.5)])[crop]
    cv2.imwrite(OUT + "mask.png", cv2.resize((mask * 255).clip(0, 255).astype("u1"), (TW // 2, TH // 2),
                                             interpolation=cv2.INTER_AREA))

    # painted stars, for the twinkle
    lum = im.mean(2)
    peak = cv2.GaussianBlur(lum, (0, 0), 1.5) - cv2.GaussianBlur(lum, (0, 0), 9)
    peak[(sky < .8) | (yy > 720)] = 0
    lines = []
    while len(lines) < 70:
        _, v, _, (x, y) = cv2.minMaxLoc(peak)
        if v < 22:
            break
        lines.append(f"star {x / GW:.4f} {(y - Y0) / GH:.4f}")
        cv2.circle(peak, (x, y), 16, 0, -1)
    open(W + "stars.txt", "w").write("\n".join(lines) + "\n")
    print(len(lines), "stars")


if __name__ == "__main__":
    main()
