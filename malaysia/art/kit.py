"""Small SVG kit: gradients, a day layer and a lamp-light layer, and the shapes that several places share."""
import math
import os
import random
import subprocess
import tempfile
from pathlib import Path

INK = "#3a2340"
GOLD = "url(#gold)"
BROWSERS = (os.environ.get("CHROME", ""), "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "/usr/bin/chromium", "/usr/bin/google-chrome")
_n = [0]


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def lin(*stops, x1=0, y1=0, x2=0, y2=1):
    """a gradient; returns (reference, definition)"""
    _n[0] += 1
    i = f"g{_n[0]}"
    s = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a[0] if a else 1}"/>' for o, c, *a in stops)
    return f"url(#{i})", f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'


COMMON = '''<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff3c4"/><stop offset=".35" stop-color="#f3c65f"/><stop offset=".65" stop-color="#d9992f"/><stop offset="1" stop-color="#ffe49a"/></linearGradient>
<linearGradient id="goldv" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff2bd"/><stop offset=".5" stop-color="#f0bd52"/><stop offset="1" stop-color="#b97a22"/></linearGradient>
<linearGradient id="side" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity=".28"/><stop offset=".35" stop-color="#fff" stop-opacity="0"/><stop offset=".62" stop-color="#4a1f5c" stop-opacity="0"/><stop offset="1" stop-color="#4a1f5c" stop-opacity=".30"/></linearGradient>
<linearGradient id="foot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a1f5c" stop-opacity="0"/><stop offset="1" stop-color="#4a1f5c" stop-opacity=".35"/></linearGradient>
<radialGradient id="halo"><stop offset="0" stop-color="#ffd98a" stop-opacity=".95"/><stop offset=".3" stop-color="#ffb347" stop-opacity=".42"/><stop offset="1" stop-color="#ff9a2e" stop-opacity="0"/></radialGradient>
<radialGradient id="ball" cx=".36" cy=".28" r=".85"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#3a1550" stop-opacity=".38"/></radialGradient>
<filter id="b2" x="-.2" y="-.2" width="1.4" height="1.4"><feGaussianBlur stdDeviation="2"/></filter>
<filter id="b6" x="-.3" y="-.3" width="1.6" height="1.6"><feGaussianBlur stdDeviation="6"/></filter>
<filter id="b18" x="-.4" y="-.4" width="1.8" height="1.8"><feGaussianBlur stdDeviation="18"/></filter>'''


class Art:
    """Collects shapes. day = the painted picture, lamp = only what shines at night (on black)."""

    def __init__(self, seed=1):
        self.day, self.lamp, self.defs = [], [], []
        self.r = random.Random(seed)

    def g(self, *stops, **k):
        ref, d = lin(*stops, **k)
        self.defs.append(d)
        return ref

    def v(self, a, b, c=None):
        """vertical gradient between colours"""
        return self.g((0, a), (.5, b), (1, c)) if c else self.g((0, a), (1, b))

    def add(self, s):
        self.day.append(s)

    def shine(self, s):
        self.lamp.append(s)

    def both(self, s):
        self.day.append(s)
        self.lamp.append(s)

    def hide(self, s):
        """something in front of the lamps: black in the lamp layer"""
        self.day.append(s)

    def path(self, d, fill, stroke="none", w=0, o=1, extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" opacity="{o}" {extra}/>')

    def rect(self, x, y, w, h, fill, rx=0, o=1, stroke="none", sw=0):
        self.add(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{rx}" fill="{fill}" opacity="{o}" stroke="{stroke}" stroke-width="{sw}"/>')

    def dot(self, x, y, r, fill, o=1, ry=None):
        self.add(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(r)}" ry="{f(ry or r)}" fill="{fill}" opacity="{o}"/>')

    def win(self, x, y, w, h, glass="#7fb6d6", rx=2, light="#ffcf73", chance=.8, frame=None):
        """a window that is lit at night"""
        self.rect(x, y, w, h, glass, rx, stroke=frame or "none", sw=2 if frame else 0)
        self.add(f'<path d="M{f(x)} {f(y + h)} L{f(x + w * .55)} {f(y)} H{f(x)} Z" fill="#fff" opacity=".28"/>')
        if self.r.random() < chance:
            self.shine(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{rx}" fill="{light}" opacity="{f(.62 + .38 * self.r.random())}"/>')

    def lamp_at(self, x, y, r=60, c="#ffe2a0"):
        self.shine(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}" fill="url(#halo)"/><circle cx="{f(x)}" cy="{f(y)}" r="{f(r * .13)}" fill="{c}"/>')

    # ---- nature
    def hills(self, y, amp, fill, step=130, base=1080, rough=0, o=1, x0=-60, x1=2460, bumps=0, bump="#000"):
        r, p, x = self.r, [], x0
        while x <= x1 + step:
            p.append((x, y - amp * r.random()))
            x += step * (.7 + .6 * r.random())
        d = smooth(p) + f" L{f(p[-1][0])} {base} L{x0} {base} Z"
        self.path(d, fill, o=o)
        if bumps:
            for k in range(bumps):
                i = r.randrange(len(p) - 1)
                t = r.random()
                px, py = p[i][0] + (p[i + 1][0] - p[i][0]) * t, p[i][1] + (p[i + 1][1] - p[i][1]) * t
                q = 10 + 16 * r.random()
                self.dot(px, py + q * .5, q, fill, o)
        return p

    def bush(self, x, y, s, a="#3fae6b", b="#1f7d58", flowers=None, n=7):
        r = self.r
        g = self.v(a, b)
        for k in range(n):
            t = k / (n - 1) * 2 - 1
            self.dot(x + t * 46 * s, y - (1 - t * t) * 26 * s - 8 * s, (24 + 6 * r.random()) * s, g)
        self.rect(x - 58 * s, y - 14 * s, 116 * s, 16 * s, b, 8 * s)
        for k in range(n):
            self.dot(x + (r.random() * 2 - 1) * 46 * s, y - (12 + 34 * r.random()) * s, 6 * s, "#fff", .13)
        if flowers:
            for k in range(6):
                hibiscus(self, x + (r.random() * 2 - 1) * 50 * s, y - (8 + 34 * r.random()) * s, 10 * s, flowers)

    def tree(self, x, y, s, a="#58c27d", b="#1f7a5a"):
        self.path(f"M{f(x - 7 * s)} {f(y)} Q{f(x - 3 * s)} {f(y - 60 * s)} {f(x - 5 * s)} {f(y - 90 * s)} H{f(x + 5 * s)} Q{f(x + 3 * s)} {f(y - 60 * s)} {f(x + 8 * s)} {f(y)} Z", "#7a4b3a")
        g = self.v(a, b)
        for dx, dy, q in ((-34, -96, 34), (34, -96, 34), (0, -84, 36), (-20, -128, 33), (22, -130, 32), (0, -150, 28)):
            self.dot(x + dx * s, y + dy * s, q * s, g)
        for dx, dy, q in ((-28, -112, 12), (-10, -150, 11), (18, -138, 9)):
            self.dot(x + dx * s, y + dy * s, q * s, "#fff", .22)

    def palm(self, x, y, h, lean=30, s=1.0):
        tx, ty = x + lean, y - h
        self.path(f"M{f(x - 13 * s)} {f(y)} Q{f(x + lean * .1 - 8 * s)} {f(y - h * .5)} {f(tx - 6 * s)} {f(ty)} H{f(tx + 6 * s)} Q{f(x + lean * .1 + 9 * s)} {f(y - h * .5)} {f(x + 13 * s)} {f(y)} Z",
                  self.g((0, "#c08a5a"), (1, "#7d4f3c"), x2=1, y2=0))
        for k in range(int(h / 26)):
            t = (k + .5) / (h / 26)
            cx = x + lean * t * t
            self.path(f"M{f(cx - 9 * s)} {f(y - h * t)} q{f(9 * s)} {f(6 * s)} {f(18 * s)} 0", "none", "#6a3f33", 2, .45)
        for a, l in ((-165, 150), (-15, 150), (165, 125), (15, 125), (-130, 130), (-50, 130), (-95, 110)):
            q = math.radians(a)
            ex, ey = tx + math.cos(q) * l * s, ty + math.sin(q) * l * s * .75 + 42 * s
            mx, my = tx + math.cos(q) * l * .5 * s, ty + math.sin(q) * l * .6 * s - 34 * s
            g = self.v("#7fd67a", "#1f8a5c")
            self.path(f"M{f(tx)} {f(ty)} Q{f(mx)} {f(my - 14 * s)} {f(ex)} {f(ey)} Q{f(mx)} {f(my + 34 * s)} {f(tx)} {f(ty + 5 * s)} Z", g)
            self.path(f"M{f(tx)} {f(ty)} Q{f(mx)} {f(my + 6 * s)} {f(ex)} {f(ey)}", "none", "#d7f5a0", 2, .5)
        for dx in (-9, 9, 0):
            self.dot(tx + dx * s, ty + 11 * s, 10 * s, "#8a5a34")
            self.dot(tx + dx * s - 3, ty + 8 * s, 3 * s, "#fff", .4)

    def lamppost(self, x, y, h=190, two=True):
        self.rect(x - 4, y - h, 8, h, "#3d2a55", 3)
        self.rect(x - 11, y - 16, 22, 16, GOLD, 4)
        self.rect(x - 7, y - h * .55, 14, 7, GOLD, 3)
        for s in ((-1, 1) if two else (0,)):
            if s:
                self.path(f"M{f(x)} {f(y - h + 14)} q{18 * s} -22 {32 * s} -2", "none", "#3d2a55", 5)
            lx, ly = x + 32 * s, y - h + (18 if s else -12)
            self.dot(lx, ly, 14, "#fff4cf")
            self.dot(lx, ly, 14, "url(#ball)")
            self.path(f"M{f(lx - 11)} {f(ly - 10)} q11 -12 22 0 Z", GOLD)
            self.lamp_at(lx, ly, 74)

    def lanterns(self, x0, y0, x1, y1, n=6, sag=46, s=1.0, cols=("#e63950",)):
        self.path(f"M{f(x0)} {f(y0)} Q{f((x0 + x1) / 2)} {f((y0 + y1) / 2 + sag * 2)} {f(x1)} {f(y1)}", "none", "#5a2b3f", 2.5)
        for k in range(n):
            t = (k + .5) / n
            x = x0 + (x1 - x0) * t
            y = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * ((y0 + y1) / 2 + sag * 2) + t * t * y1
            lantern(self, x, y, s, cols[k % len(cols)])

    # ---- ground everybody walks on
    def promenade(self, y=868):
        """the same in every place, so that one place runs into the next"""
        self.rect(-10, y, 2420, 1090 - y, self.v("#fff1da", "#e9c9a4"))
        self.rect(-10, y, 2420, 7, "#fffaf0")
        for k in range(61):
            x = k * 40
            self.path(f"M{x} {y + 40} l20 -13 l20 13 l-20 13 Z", "#e0a25a", o=.55)
            self.path(f"M{x + 10} {y + 40} l10 -6.5 l10 6.5 l-10 6.5 Z", "#1f8a8f", o=.75)
        self.rect(-10, y + 23, 2420, 3, "#d9a04a", o=.8)
        self.rect(-10, y + 54, 2420, 3, "#d9a04a", o=.8)

    def svg(self, layer, w=2400, h=1080, y0=0):
        body = "".join(self.day if layer == "day" else self.lamp)
        back = "" if layer == "day" else f'<rect x="-10" y="-10" width="{w + 20}" height="{y0 + h + 20}" fill="#000"/>'
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {y0} {w} {h}" width="{w}" height="{h}"><defs>{COMMON}{"".join(self.defs)}</defs>{back}{body}</svg>'


def smooth(p):
    """a soft curve through points"""
    d = f"M{f(p[0][0])} {f(p[0][1])}"
    for i in range(1, len(p)):
        a, b = p[i - 1], p[i]
        m = (a[0] + b[0]) / 2
        d += f" C{f(m)} {f(a[1])} {f(m)} {f(b[1])} {f(b[0])} {f(b[1])}"
    return d


def lantern(a, x, y, s=1.0, c="#e63950"):
    a.add(f'<g transform="translate({f(x)} {f(y)}) scale({s})"><path d="M0 0 v8" stroke="#5a2b3f" stroke-width="2"/><rect x="-8" y="7" width="16" height="6" rx="2" fill="{GOLD}"/>'
          f'<ellipse cy="27" rx="21" ry="17" fill="{c}"/><path d="M-9 12 Q-15 27 -9 42 M9 12 Q15 27 9 42 M0 10 V44" stroke="#ffd98a" stroke-width="1.6" fill="none" opacity=".8"/><ellipse cy="27" rx="21" ry="17" fill="url(#ball)"/>'
          f'<rect x="-8" y="41" width="16" height="5" rx="2" fill="{GOLD}"/><path d="M0 46 v14 M-4 46 v11 M4 46 v11" stroke="#f3c65f" stroke-width="2"/></g>')
    a.shine(f'<circle cx="{f(x)}" cy="{f(y + 27 * s)}" r="{f(54 * s)}" fill="url(#halo)" opacity=".8"/><ellipse cx="{f(x)}" cy="{f(y + 27 * s)}" rx="{f(20 * s)}" ry="{f(16 * s)}" fill="#ff7a4a"/>')


def hibiscus(a, x, y, s, c="#ff4d6d", turn=None):
    t = a.r.random() * 72 if turn is None else turn
    p = "".join(f'<path d="M0 0 C-9 -5 -9 -17 0 -18 C9 -17 9 -5 0 0 Z" transform="rotate({k * 72})"/>' for k in range(5))
    a.add(f'<g transform="translate({f(x)} {f(y)}) rotate({f(t)}) scale({f(s / 14)})"><g fill="{c}" stroke="#fff" stroke-opacity=".35" stroke-width="1.2">{p}</g><circle r="4" fill="#a3123f" opacity=".7"/><path d="M0 0 L7 -10" stroke="#ffd54a" stroke-width="3" stroke-linecap="round"/></g>')


def heights(s):
    return [float(v) for v in s.split()]


def render(svg, out, w, h):
    """transparent PNG with a headless browser"""
    exe = next(b for b in BROWSERS if b and Path(b).exists())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        page = Path(t) / "p.html"
        page.write_text(f'<!doctype html><meta charset="utf-8"><body style="margin:0;background:transparent">{svg}', encoding="utf-8")
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars", f"--user-data-dir={t}/u", "--default-background-color=00000000",
                        "--force-device-scale-factor=1", f"--window-size={w},{h}", f"--screenshot={Path(out).resolve()}", page.as_uri()], check=True, capture_output=True, timeout=120)
