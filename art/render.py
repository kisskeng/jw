"""Renders one clip:  render.py land|port idle|change OUTFIT OUT.mp4   (needs $ART_DIR, ffmpeg)

idle   : 6 s perfect loop of one outfit.
change : 2.5 s, starts on frame 0 of OUTFIT's loop and ends on frame 0 of the next outfit's loop.
"""
import subprocess
import sys
import cv2
import numpy as np
from scene import OUTFITS, Scene, smooth

cv2.setNumThreads(1)
FPS, IDLE, CHANGE = 24, 144, 60
TAU = 2 * np.pi


class Motion:
    def __init__(self, sc):
        self.sc = sc
        rng = np.random.default_rng(25)
        room, W, H = sc.room, sc.W, sc.H
        free = 1 - sc.a_people[..., 0]
        free[sc.line:] = 0
        # string lights: small warm highlights, split in three groups that pulse out of step
        b, g, r = room[..., 0], room[..., 1], room[..., 2]
        hot = (smooth(r, 215, 245) * smooth(g, 150, 205)).astype("f4")
        n, lab, st, cen = cv2.connectedComponentsWithStats((hot > .4).astype("u1"))
        group = np.full(n, -1)
        for i in range(1, n):
            if 4 < st[i, 4] < 700 * (W * H) / 2e6:
                group[i] = rng.integers(3)
        self.glow = []
        for j in range(3):
            m = (group == j)[lab].astype("f4")
            halo = cv2.GaussianBlur(m, (0, 0), 3) * .8 + cv2.GaussianBlur(m, (0, 0), 11) * 2.0
            halo = np.clip(halo, 0, 1) * free
            self.glow.append((halo[..., None] * np.array([45, 105, 165], "f4")).astype("f4"))
        # fire glow (landscape room only)
        self.fire = None
        if not sc.portrait:
            yy, xx = np.mgrid[:H, :W].astype("f4")
            d = np.hypot((xx - .512 * W) / 330, (yy - .47 * H) / 230)
            f = np.exp(-d * d * 1.6) * (free * .9 + .1)
            self.fire = (f[..., None] * room * np.array([.10, .22, .32], "f4")).astype("f4")
        # snow falls outside: only on the blue of the window panes
        blue = smooth(b - r, 14, 36) * free
        blue[:, int(W * (.30 if sc.portrait else .27)):] = 0
        self.pane = cv2.GaussianBlur(cv2.morphologyEx(blue.astype("f4"), cv2.MORPH_CLOSE, np.ones((9, 9))),
                                     (0, 0), 1.2)
        ys, xs = np.where(self.pane > .5)
        self.win = xs.min(), ys.min(), xs.max(), ys.max()
        x0, y0, x1, y1 = self.win
        n = 130
        self.flakes = np.stack([rng.uniform(x0, x1, n), rng.uniform(0, 1, n), rng.integers(1, 3, n),
                                rng.uniform(1.0, 2.9, n), rng.uniform(0, TAU, n), rng.uniform(4, 14, n)], 1)
        n = 26  # slow golden dust in the room, kept off faces by being drawn behind the family
        self.dust = np.stack([rng.uniform(0, W, n), rng.uniform(.05 * H, sc.line, n), rng.uniform(2, 5, n),
                              rng.uniform(0, TAU, n), rng.integers(1, 3, n), rng.uniform(10, 34, n)], 1)
        n = 230  # sparkles of the costume change
        cx, _ = sc.pt(400, 650)
        self.spark = np.stack([rng.uniform(cx - 560 * sc.s / 1.32, cx + 420 * sc.s / 1.32, n),
                               rng.uniform(-.06, .06, n), rng.uniform(5, 17, n), rng.uniform(-.09, .09, n),
                               rng.uniform(-60, 60, n), rng.uniform(.18, .42, n)], 1)

    def ambient(self, img, u):
        """Lights, fire, snow and dust at loop phase u in [0, 1)."""
        for j, g in enumerate(self.glow):
            img += g * (.5 + .5 * np.sin(TAU * ((2 + j % 2) * u + j / 3)))
        if self.fire is not None:
            a = .5 + .22 * np.sin(TAU * 7 * u) + .16 * np.sin(TAU * 11 * u + 1) + .12 * np.sin(TAU * 17 * u + 2)
            img += self.fire * a
        x0, y0, x1, y1 = self.win
        h, w = y1 - y0, x1 - x0
        lay = np.zeros((h, w), "f4")
        for x, p, k, r, ph, amp in self.flakes:
            y = ((p + k * u) % 1) * (h + 12) - 6
            xx = x - x0 + amp * np.sin(TAU * u + ph)
            cv2.circle(lay, (int(xx * 16), int(y * 16)), int(r * 16), .55 + .12 * r, -1, cv2.LINE_AA, 4)
        lay = cv2.GaussianBlur(lay, (0, 0), .8) * self.pane[y0:y1, x0:x1]
        img[y0:y1, x0:x1] += lay[..., None] * np.array([225, 215, 205], "f4")
        for x, y, r, ph, k, amp in self.dust:
            a = max(0.0, np.sin(TAU * k * u + ph)) ** 2
            if a > .02:
                self.star(img, x + amp * np.sin(TAU * u + ph), y - amp * np.cos(TAU * u + ph), r, a * .5,
                          back=True)

    def star(self, img, x, y, r, a, back=False):
        R = int(r * 3.2) + 2
        xi, yi = int(x), int(y)
        X0, Y0, X1, Y1 = max(xi - R, 0), max(yi - R, 0), min(xi + R, img.shape[1]), min(yi + R, img.shape[0])
        if X1 <= X0 or Y1 <= Y0:
            return
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype("f4")
        dx, dy = np.abs(xx - x) / r, np.abs(yy - y) / r
        v = np.exp(-(dx * dx + dy * dy) * 2.2)
        if not back:
            v = v + np.exp(-dx * 1.5 - dy * 9) + np.exp(-dy * 1.5 - dx * 9)
        v = np.clip(v, 0, 1.3) * a
        if back:
            v = v * (1 - self.sc.a_people[Y0:Y1, X0:X1, 0])
        img[Y0:Y1, X0:X1] += v[..., None] * np.array([150, 215, 255], "f4")


def frame_layers(sc, img, k, u, hop=0.0, squash=0.0):
    sc.draw_hats(img, k, .9 * np.sin(TAU * 2 * u))
    sc.draw_bear(img, k, 1.6 * np.sin(TAU * 2 * u), hop, squash + .006 * np.sin(TAU * 3 * u))


def with_shadow(sc, k):
    i = sc.still(k)
    sc.floor_shadow(i, (sc.bear_at[0], sc.bear_at[1] - 4), (sc.bear_h * .42, 20), .6)
    return i.astype("f4")


def idle(sc, mo, k):
    base = with_shadow(sc, k)
    for f in range(IDLE):
        u = f / IDLE
        img = base.copy()
        mo.ambient(img, u)
        frame_layers(sc, img, k, u)
        yield img


def change(sc, mo, k):
    k2 = (k + 1) % len(OUTFITS)
    a, b = with_shadow(sc, k), with_shadow(sc, k2)
    yy = np.arange(sc.H, dtype="f4")[:, None, None]
    top, bot = sc.pt(0, 330)[1], sc.bear_at[1] + 30
    end = None
    for f in range(CHANGE + 1):
        t = f / CHANGE
        u = (f / IDLE) % 1
        # the sweep line travels from the table up to the hats
        p = np.clip((t - .14) / .5, 0, 1)
        line = bot + 60 + (top - bot - 120) * p
        w = smooth(yy, line - 34, line + 34).astype("f4")  # 1 below the line = new outfit
        hop = 26 * abs(np.sin(np.pi * np.clip((t - .05) / .5, 0, 1) * 2)) * (1 - .4 * t)
        i1 = a.copy()
        frame_layers(sc, i1, k, u, hop)
        i2 = b.copy()
        frame_layers(sc, i2, k2, u, hop)
        img = i1 * (1 - w) + i2 * w
        mo.ambient(img, u)
        live = smooth(t, .10, .2) * (1 - smooth(t, .60, .72))
        if live > 0:
            band = np.exp(-((yy - line) / 26) ** 2) * .30 * live
            xs = np.arange(sc.W, dtype="f4")[None, :, None]
            cx = sc.pt(330, 0)[0]
            band = band * np.exp(-((xs - cx) / (560 * sc.s / 1.32)) ** 4)
            img += band * np.array([110, 190, 255], "f4")
        for x, dy, r, dt, vx, life in mo.spark:
            t0 = .14 + .5 * np.clip(.5 + dy * 8, 0, 1) + dt * .3
            q = (t - t0) / life
            if 0 < q < 1:
                y0 = bot + 60 + (top - bot - 120) * np.clip((t0 - .14) / .5, 0, 1)
                mo.star(img, x + vx * q, y0 - 40 * q + 90 * q * q + dy * 300, r * (1 - .5 * q), np.sin(np.pi * q) ** .7)
        if t > .8:  # land exactly on frame 0 of the next loop
            if end is None:
                end = b.copy()
                mo.ambient(end, 0)
                frame_layers(sc, end, k2, 0)
            m = float(smooth(t, .8, 1.0))
            img = img * (1 - m) + end * m
        yield img


def main():
    orient, kind, k, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
    sc = Scene(orient == "port")
    mo = Motion(sc)
    ff = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{sc.W}x{sc.H}",
         "-r", str(FPS), "-i", "-", "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
         "-c:v", "libx264", "-threads", "1", "-preset", "medium", "-profile:v", "main", "-level", "4.1",
         # one keyframe per clip: repeated keyframes make a still scene pulse once a second
         "-bf", "0", "-refs", "2", "-g", "250", "-sc_threshold", "0", "-crf", "17", "-maxrate", "9M",
         "-bufsize", "9M", "-x264-params", "ipratio=1.1",
         "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
         "-movflags", "+faststart", "-video_track_timescale", "24000", out], stdin=subprocess.PIPE)
    for img in (idle if kind == "idle" else change)(sc, mo, k):
        ff.stdin.write(img.clip(0, 255).astype("u1").tobytes())
    ff.stdin.close()
    sys.exit(ff.wait())


if __name__ == "__main__":
    main()
