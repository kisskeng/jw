"""Builds the still layers: room, family cutout with adult outfits, hats, teddy bears.

The children are never altered: outfit recolouring and hats are applied to the two adults only.
Inputs live in $ART_DIR (photo.jpg, m_people.png, m_vase.png, room*.png, hats.png, bears.png).
"""
import os
import cv2
import numpy as np

A = os.environ["ART_DIR"].rstrip("/") + "/"
OUTFITS = ("original", "santa", "elf", "reindeer")
# BGR cloth colours: (dress, tee)
CLOTH = {"santa": ((34, 24, 178), (34, 24, 172)), "elf": ((52, 112, 28), (50, 104, 26)),
         "reindeer": ((62, 98, 156), (44, 70, 116))}
CUT_Y = 846  # photo row that meets the far edge of the table


def smooth(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def poly(shape, pts, zoomed=True):
    m = np.zeros(shape, "u1")
    p = np.array(pts, "f")
    if zoomed:  # points were read off a 2x crop starting at (370, 560)
        p = p / 2 + (370, 560)
    cv2.fillPoly(m, [np.round(p).astype("i4")], 1)
    return m.astype("f4")


def adult_masks(im):
    f = im.astype("f4")
    b, g, r = f[..., 0], f[..., 1], f[..., 2]
    sh = im.shape[:2]
    area = poly(sh, [(205, 70), (275, 95), (315, 135), (345, 195), (375, 245), (392, 300), (366, 340),
                     (350, 420), (320, 480), (290, 500), (285, 600), (20, 600), (45, 505), (125, 462),
                     (131, 430), (92, 285), (70, 235), (110, 200), (150, 150)])
    teal = (g + b) / 2 - r
    dress = area * smooth(teal, 1, 11) * smooth((g + b) / 2, 45, 80)
    # thin turquoise slivers beside hair and the boy's sleeve
    rim = cv2.dilate(area, np.ones((31, 31)))
    rim[:, 570:] = 0
    rim = np.maximum(rim, poly(sh, [(150, 60), (330, 60), (330, 160), (150, 200)]))
    rim = np.maximum(rim, poly(sh, [(352, 622), (400, 622), (400, 690), (352, 690)], False))
    dress = np.maximum(dress, rim * smooth(teal, 12, 24) * smooth(g, 60, 95) * smooth(g - r, 6, 14))
    # hard lock: the boy's shirt and arm (traced), and her jeans below the hem
    dress *= 1 - poly(sh, [(0, 640), (364, 656), (385, 667), (400, 681), (408, 692), (411, 703), (411, 725),
                           (417, 740), (424, 752), (430, 768), (433, 780), (432, 790), (420, 798),
                           (406, 806), (407, 829), (470, 834), (520, 838), (520, 900), (0, 900)], False)
    dress = cv2.GaussianBlur(cv2.morphologyEx(dress, cv2.MORPH_CLOSE, np.ones((5, 5))), (0, 0), .7)

    area = poly(sh, [(270, 66), (318, 46), (375, 100), (432, 100), (476, 44), (560, 72), (628, 108),
                     (648, 200), (684, 344), (672, 420), (712, 450), (748, 540), (738, 566), (690, 480),
                     (640, 470), (560, 440), (470, 372), (405, 356), (366, 300), (384, 280), (366, 220),
                     (352, 180), (330, 120)])
    gc = np.where(area > 0, cv2.GC_PR_FGD, cv2.GC_BGD).astype("u1")
    skin = (r - b > 52) & (r - g > 22)
    gc[(area > 0) & skin] = cv2.GC_BGD
    gc[(area > 0) & (g < 90)] = cv2.GC_BGD
    gc[(area > 0) & (g > 205) & (r - b < 25)] = cv2.GC_FGD
    cv2.grabCut(im, gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
    tee = ((gc == 1) | (gc == 3)).astype("f4")
    printed = poly(sh, [(362, 190), (400, 160), (425, 215), (445, 275), (520, 372), (470, 372),
                        (410, 335), (384, 290)])
    tee = np.maximum(tee, printed * (1 - smooth(r - g, 18, 34)))
    shoulder = poly(sh, [(268, 66), (300, 48), (322, 46), (345, 80), (372, 104), (372, 180), (340, 160)])
    tee = np.maximum(tee, shoulder * smooth(g, 105, 140) * (1 - smooth(r - g, 16, 30)) * (1 - smooth(teal, 0, 8)))
    # pull in the pale one-pixel fringe left around the collar and arm
    tee = np.maximum(tee, cv2.dilate(tee, np.ones((5, 5))) * (1 - smooth(r - g, 14, 28)) * smooth(g, 90, 130)
                     * (1 - smooth(teal, 4, 12)))
    tee *= 1 - poly(sh, [(352, 292), (408, 292), (414, 352), (472, 366), (560, 400), (604, 440),
                         (604, 600), (350, 600)])
    tee = cv2.morphologyEx(tee, cv2.MORPH_CLOSE, np.ones((3, 3)))
    return dress, cv2.GaussianBlur(tee, (0, 0), .7)


def dye(im, mask, colour, ref, gamma):
    lum = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype("f4") / ref
    cloth = np.array(colour, "f4") * (np.clip(lum, 0, 1.25) ** gamma)[..., None]
    cloth += 38 * smooth(lum, .95, 1.2)[..., None]
    return im * (1 - mask[..., None]) + cloth * mask[..., None]


def key(img, box, scale=4):
    """Cuts one prop off its flat blue background. Returns premultiplied BGRA float."""
    x0, y0, x1, y1 = [int(v * scale) for v in box]
    c = img[max(0, y0):y1, x0:x1].astype("f4")
    bg = np.median(np.concatenate([c[:, :6].reshape(-1, 3), c[:, -6:].reshape(-1, 3)]), 0)
    blue = c[..., 0] - np.maximum(c[..., 1] * .55 + c[..., 2] * .45, c[..., 2])
    ref = bg[0] - max(bg[1] * .55 + bg[2] * .45, bg[2])
    a = 1 - smooth(blue / ref, .18, .8)
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > .5).astype("u1"))
    keep = 1 + np.argmax(st[1:, 4]) if n > 1 else 0
    a *= cv2.dilate((lab == keep).astype("u1"), np.ones((5, 5)))
    fg = (c - bg * (1 - a[..., None])) / np.maximum(a[..., None], .05)
    fg = np.clip(fg, 0, 255)
    fg[..., 0] = np.minimum(fg[..., 0], np.maximum(fg[..., 1], fg[..., 2]) * 1.03)  # despill
    return np.dstack([fg * a[..., None], a * 255])


def stamp(dst, spr, anchor, at, scale, deg):
    """Alpha-composites premultiplied sprite `spr` so that its `anchor` lands on `at`."""
    M = cv2.getRotationMatrix2D(anchor, deg, scale)
    M[:, 2] += np.array(at) - np.array(anchor)
    h, w = spr.shape[:2]
    c = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]]) @ M.T
    x0, y0 = np.maximum(np.floor(c.min(0)).astype(int) - 1, 0)
    x1, y1 = np.minimum(np.ceil(c.max(0)).astype(int) + 1, (dst.shape[1], dst.shape[0]))
    if x1 <= x0 or y1 <= y0:
        return
    M[:, 2] -= (x0, y0)
    s = cv2.warpAffine(spr, M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR)
    d = dst[y0:y1, x0:x1]
    a = s[..., 3:] / 255
    d[..., :3] = d[..., :3] * (1 - a) + s[..., :3]
    if d.shape[2] == 4:
        d[..., 3:] = d[..., 3:] * (1 - a) + s[..., 3:]


def shrink(spr, f):
    return cv2.resize(spr, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)


class Scene:
    def __init__(self, portrait):
        self.portrait = portrait
        if portrait:
            self.W, self.H, room, line = 1080, 1920, "roomp.png", 433 / 596
            self.s, self.ox = 1.42, -3
            self.bear_at, self.bear_h = (250, 1838), 400
        else:
            self.W, self.H, room, line = 1920, 1080, "room.png", 260.5 / 335
            self.s, self.ox = 1.32, 492
            self.bear_at, self.bear_h = (400, 1028), 345
        self.line = int(line * self.H)
        self.oy = self.line - CUT_Y * self.s + 4
        r = cv2.imread(A + room)
        r = r[4:-8, 4:-4]
        self.room = cv2.resize(r, (self.W, self.H), interpolation=cv2.INTER_AREA).astype("f4")
        self._family()
        self._props()

    def pt(self, x, y):
        return x * self.s + self.ox, y * self.s + self.oy

    def _place(self, layer):
        M = np.float32([[self.s, 0, self.ox], [0, self.s, self.oy]])
        return cv2.warpAffine(layer, M, (self.W, self.H), flags=cv2.INTER_CUBIC)

    def _family(self):
        im = cv2.imread(A + "photo.jpg")
        people = cv2.imread(A + "m_people.png", 0).astype("f4") / 255
        vase = cv2.imread(A + "m_vase.png", 0).astype("f4") / 255
        h, w = people.shape
        yy, xx = np.mgrid[:h, :w].astype("f4")
        # the mask model leaves a faint halo; tighten it a little so no dark sofa shows
        edge = smooth(cv2.erode(people, np.ones((3, 3))), .25, .85)
        # vase and flowers below the table edge: flowers from the people mask, the pot from the other
        pot = smooth(vase, .5, .9) * poly((h, w), [(596, 915), (637, 915), (637, 985), (634, 1002),
                                                  (616, 1008), (598, 1002), (595, 985)], False)
        bouquet = edge * poly((h, w), [(511, 805), (668, 805), (660, 858), (676, 874), (681, 900),
                                       (674, 924), (660, 950), (640, 962), (606, 955), (592, 924),
                                       (548, 930), (546, 918), (522, 896), (516, 868), (511, 850)], False)
        self.vase = np.maximum(pot, bouquet) * smooth(yy, CUT_Y - 12, CUT_Y - 2)
        dress, tee = adult_masks(im)
        self.masks = dress, tee
        f = im.astype("f4")
        self.people = []
        warm = np.array([.89, .955, 1.0], "f4")  # daylight photo -> evening room
        a_people, a_vase = self._place(edge), self._place(self.vase)
        # contact shadow on the sofa behind the family
        sh = cv2.GaussianBlur(a_people, (0, 0), 26)
        sh = np.roll(sh, 10, 0)
        self.shadow = 1 - .5 * np.clip(sh, 0, 1)
        for name in OUTFITS:
            q = f
            if name in CLOTH:
                q = dye(q.astype("u1"), dress, CLOTH[name][0], 205, 1.25)
                q = dye(q.clip(0, 255).astype("u1"), tee, CLOTH[name][1], 238, 1.7)
            q = q * warm * .94
            up = self._place(q).clip(0, 255)
            up += .25 * (up - cv2.GaussianBlur(up, (0, 0), 1.6))
            self.people.append(up.clip(0, 255))
        self.a_people = np.clip(a_people, 0, 1)[..., None]
        self.a_vase = np.clip(a_vase, 0, 1)[..., None]
        self.a_people[self.line + 4:] = 0

    def _props(self):
        hats, bears = cv2.imread(A + "hats.png"), cv2.imread(A + "bears.png")
        k = self.s / 1.4 / 2  # working scale of the prop bitmaps
        def prop(box, brim, half, lining=None):  # box, brim centre, brim width in 596 px sheet units
            spr = key(hats, box)
            if lining:  # cut out the inside of the hat, which a head would hide
                m = np.zeros(spr.shape[:2], "f4")
                cv2.fillPoly(m, [np.int32((np.array(lining, "f") - box[:2]) * 4)], 1)
                spr = spr * (1 - cv2.GaussianBlur(m, (0, 0), 3))[..., None]
            spr = shrink(spr, k) * (.93, .97, 1, 1)
            u = 4 * k
            return spr.astype("f4"), ((brim[0] - box[0]) * u, (brim[1] - box[1]) * u), half * u
        red_r = prop((26, 0, 200, 134), (94, 100), 122, [(38, 116), (50, 111), (70, 109), (90, 108.5), (115, 110), (135, 113),
                                                        (147, 118), (151, 122), (156, 136), (30, 136)])
        red_l = prop((202, 0, 376, 134), (306, 102), 120, [(249, 124), (262, 116), (285, 112), (305, 110.5), (325, 111), (345, 113),
                                                            (360, 118), (366, 136), (246, 136)])
        elf = prop((40, 171, 172, 335), (105, 316), 116)
        bell = np.zeros((40, 40, 4), "f4")  # the generated bell upscaled badly: draw a plain gold one
        yy, xx = np.mgrid[:40, :40].astype("f4")
        ball = 1 - smooth(np.hypot(xx - 20, yy - 20), 15, 17)
        shine = 1 - smooth(np.hypot(xx - 15, yy - 14), 0, 20)
        bell[..., :3] = (np.array([40, 130, 190]) + np.array([130, 110, 65]) * shine[..., None]) * ball[..., None]
        bell[..., 3] = 255 * ball
        elf = (cv2.copyMakeBorder(elf[0], 24, 0, 0, 0, cv2.BORDER_CONSTANT), (elf[1][0], elf[1][1] + 24), elf[2])
        stamp(elf[0], bell, (20, 20), (66 * 4 * k, 24), .62 * k / .47, 0)
        stripe = prop((400, 170, 580, 335), (472, 310), 128, [(416, 329), (430, 324), (450, 321), (470, 320), (495, 322),
                                                                (515, 325), (527, 330), (540, 342), (406, 342)])
        horn = prop((204, 160, 380, 335), (294, 262), 94)
        fade = 1 - smooth(np.arange(horn[0].shape[0], dtype="f4"), horn[1][1] - 4, horn[1][1] + 16 * k * 4)
        horn = (horn[0] * fade[:, None, None], horn[1], horn[2])
        # (prop, photo position of brim centre, width in photo px, tilt)
        woman, man = (462, 509), (543, 500)
        self.hats = {
            "original": [],
            "santa": [(red_l, woman, 112, -9), (red_r, man, 116, 9)],
            "elf": [(stripe, (462, 508), 112, -9), (elf, (543, 492), 108, 9)],
            "reindeer": [(horn, (463, 512), 90, -9), (horn, (542, 498), 92, 9)],
        }
        self.bears = []
        for x0, x1 in ((4, 146), (146, 296), (296, 440), (440, 592)):
            b = key(bears, (x0, 40, x1, 280))
            ys, xs = np.where(b[..., 3] > 128)
            b = b[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            self.bears.append((b * (.86, .94, 1, 1)).astype("f4"))
        # all bears share the plain bear's body scale, so only the outfit changes
        self.bear_scale = self.bear_h / self.bears[0].shape[0]
        self.bears = [shrink(b, self.bear_scale) for b in self.bears]

    def still(self, k):
        """Everything that does not move, for outfit k."""
        out = self.room * self.shadow[..., None]
        out[self.line:] = self.room[self.line:]
        out = out * (1 - self.a_people) + self.people[k] * self.a_people
        # vase shadow and vase on the table
        x, y = self.pt(615, 1002)
        self.floor_shadow(out, (x + 8, y), (62 * self.s / 1.32, 15), .55)
        return out * (1 - self.a_vase) + self.people[0] * self.a_vase

    @staticmethod
    def floor_shadow(img, at, r, amount):
        m = np.zeros(img.shape[:2], "f4")
        cv2.ellipse(m, (int(at[0]), int(at[1])), (int(r[0]), int(r[1])), 0, 0, 360, 1, -1)
        img *= 1 - amount * cv2.GaussianBlur(m, (0, 0), 9)[..., None]

    def draw_hats(self, img, k, sway=0.0):
        for (spr, brim, bw), at, width, tilt in self.hats[OUTFITS[k]]:
            stamp(img, spr, brim, self.pt(*at), width * self.s / bw, tilt + sway)

    def draw_bear(self, img, k, sway=0.0, hop=0.0, squash=0.0):
        b = self.bears[k]
        h, w = b.shape[:2]
        x, y = self.bear_at
        stamp(img, b, (w / 2, h - 12), (x, y - hop), 1 + squash, sway)


