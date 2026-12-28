"""The seven stops of the trip as cartoon pictures: far, middle and near layer, each with its lamp light. Simplified drawings, no logos."""
import math

from kit import GOLD, Art, f, hibiscus, lantern, smooth

NAMES = ("Songkhla", "Penang", "Ipoh", "Cameron Highlands", "Genting Highlands", "Batu Caves", "Kuala Lumpur")
SEA = 640


# ---- buildings -------------------------------------------------------------------------------------------------

def arch(a, x, y, w, h, fill, light=None, o=1):
    d = f"M{f(x)} {f(y + h)} V{f(y + w / 2)} A{f(w / 2)} {f(w / 2)} 0 0 1 {f(x + w)} {f(y + w / 2)} V{f(y + h)} Z"
    a.path(d, fill, o=o)
    if light:
        a.shine(f'<path d="{d}" fill="{light}" opacity="{f(.6 + .4 * a.r.random())}"/>')


def shophouse(a, x, y, w, h, c, c2, trim="#fff7e6", roof="#d9694a", door="#2f7f78"):
    """a George Town / Ipoh shophouse; y = ground"""
    t = y - h
    a.rect(x, t, w, h, a.v(c, c2))
    a.path(f"M{f(x - 6)} {f(t)} L{f(x + 12)} {f(t - 34)} H{f(x + w - 12)} L{f(x + w + 6)} {f(t)} Z", a.v(roof, "#a8413a"))
    for k in range(int(w / 13)):
        a.path(f"M{f(x + 8 + k * 13)} {f(t - 2)} l{f(3 if k * 13 < w / 2 else -3)} -30", "none", "#7d2f33", 1.6, .4)
    m = x + w / 2
    a.path(f"M{f(m - 44)} {f(t + 2)} V{f(t - 32)} Q{f(m - 30)} {f(t - 34)} {f(m - 26)} {f(t - 50)} Q{f(m)} {f(t - 78)} {f(m + 26)} {f(t - 50)} Q{f(m + 30)} {f(t - 34)} {f(m + 44)} {f(t - 32)} V{f(t + 2)} Z", trim)
    a.dot(m, t - 34, 12, GOLD)
    a.dot(m, t - 34, 6, c)
    a.rect(x - 4, t, w + 8, 9, trim, 3)
    n = 3
    ww = (w - 30) / n
    for k in range(n):
        wx = x + 15 + k * ww
        arch(a, wx + 5, t + 30, ww - 10, h * .30, trim)
        arch(a, wx + 9, t + 34, ww - 18, h * .30 - 6, "#456a86", "#ffcf73")
        for s in (0, 1):
            sx = wx + 1 if s == 0 else wx + ww - 9
            a.rect(sx, t + 46, 8, h * .30 - 18, door, 2)
    a.rect(x, t + h * .30 + 44, w, 6, trim)
    for k in range(int(w / 14)):
        a.dot(x + 8 + k * 14, t + h * .30 + 57, 4, GOLD, .9)
    g = y - h * .42
    a.rect(x - 2, g, w + 4, 12, trim, 3)
    a.path(f"M{f(x + 2)} {f(g + 12)} H{f(x + w - 2)} L{f(x + w + 6)} {f(g + 34)} H{f(x - 6)} Z", a.g(*[(k / 8, "#fff7e6" if k % 2 else c2) for k in range(9)], x2=1, y2=0), o=.95)
    for k in range(3):
        cx = x + 14 + k * (w - 28) / 3
        cw = (w - 28) / 3
        arch(a, cx + 5, g + 40, cw - 10, y - g - 40, "#5b3350", "#ffb65c")
        if k == 1:
            a.rect(cx + 13, g + 62, cw - 26, y - g - 62, door, 3)
            a.dot(cx + cw - 20, y - 26, 3, GOLD)
    a.rect(x, t, w, h, "url(#side)")
    a.rect(x, y - 46, w, 46, "url(#foot)")


def dome(a, x, y, r, c1, c2, spire=26, onion=True):
    g = a.v(c1, c2)
    if onion:
        a.path(f"M{f(x - r * .82)} {f(y)} C{f(x - r * 1.35)} {f(y - r * .72)} {f(x - r * .55)} {f(y - r * 1.18)} {f(x)} {f(y - r * 1.62)} C{f(x + r * .55)} {f(y - r * 1.18)} {f(x + r * 1.35)} {f(y - r * .72)} {f(x + r * .82)} {f(y)} Z", g)
        a.path(f"M{f(x - r * .72)} {f(y - r * .3)} Q{f(x - r * .82)} {f(y - r * .8)} {f(x - r * .22)} {f(y - r * 1.2)}", "none", "#fff", r * .12, .45)
        top = y - r * 1.62
    else:
        a.path(f"M{f(x - r)} {f(y)} A{f(r)} {f(r)} 0 0 1 {f(x + r)} {f(y)} Z", g)
        a.path(f"M{f(x - r * .74)} {f(y - r * .2)} Q{f(x - r * .66)} {f(y - r * .7)} {f(x - r * .2)} {f(y - r * .84)}", "none", "#fff", r * .11, .45)
        top = y - r
    a.path(f"M{f(x)} {f(top + 3)} V{f(top - spire)}", "none", "#e0a840", max(2, r * .07))
    a.dot(x, top - spire * .4, max(2.4, r * .1), GOLD)


def pagoda(a, x, y, w, tiers, th, body=("#fff6e6", "#f0d3ac"), roof=("#ff9a4a", "#c8453a"), shrink=.9):
    for k in range(tiers):
        q = w * shrink ** k
        ty = y - (k + 1) * th
        a.rect(x - q / 2, ty + 14, q, th - 14, a.v(*body))
        n = max(2, int(q / 32))
        for i in range(n):
            arch(a, x - q / 2 + q * (i + .5) / n - 8, ty + 26, 16, th - 30, "#8a4a52", "#ffca6a")
        a.rect(x - q / 2, ty + 14, q, th - 14, "url(#side)")
        e = q / 2 + 20
        a.path(f"M{f(x - e - 8)} {f(ty + 8)} Q{f(x - e + 8)} {f(ty + 16)} {f(x - q / 2 + 6)} {f(ty - 6)} H{f(x + q / 2 - 6)} Q{f(x + e - 8)} {f(ty + 16)} {f(x + e + 8)} {f(ty + 8)} L{f(x + e - 2)} {f(ty + 20)} H{f(x - e + 2)} Z", a.v(*roof))
        a.path(f"M{f(x - e + 2)} {f(ty + 20)} H{f(x + e - 2)}", "none", "#f6cf72", 3)
        for s in (-1, 1):
            a.dot(x + s * (e + 6), ty + 8, 3.4, GOLD)
            a.lamp_at(x + s * (e - 2), ty + 24, 24)
    q, ty = w * shrink ** tiers, y - tiers * th
    a.path(f"M{f(x - q / 2)} {f(ty)} Q{f(x - q * .1)} {f(ty - 20)} {f(x)} {f(ty - 70)} Q{f(x + q * .1)} {f(ty - 20)} {f(x + q / 2)} {f(ty)} Z", GOLD)
    a.path(f"M{f(x)} {f(ty - 66)} v-34", "none", "#e0a840", 4)
    a.dot(x, ty - 82, 6, GOLD)


def karst(a, x, y, w, h, c=("#b9c4c4", "#6f8f86"), green=("#5cc27e", "#25805e")):
    """a steep limestone hill with a green top"""
    r = a.r
    left, right, n = [], [], 5
    for k in range(n + 1):
        t = k / n
        half = w / 2 * (1 - t ** 2.4 * .72)
        left.append((x - half + (r.random() - .5) * w * .07, y - h * t))
        right.append((x + half + (r.random() - .5) * w * .07, y - h * t))
    d = f"M{f(left[0][0])} {f(y)} " + " ".join(f"L{f(p[0])} {f(p[1])}" for p in left[1:]) + f" Q{f(x)} {f(y - h * 1.14)} {f(right[-1][0])} {f(right[-1][1])} " + " ".join(f"L{f(p[0])} {f(p[1])}" for p in right[-2::-1]) + " Z"
    a.path(d, a.v(*c), a.g((0, c[0]), (1, c[1])), 16)
    for k in range(int(w / 26)):
        px = x + (r.random() - .5) * w * .72
        py = y - h * (.18 + .55 * r.random())
        a.path(f"M{f(px)} {f(py)} q{f(6 * (r.random() - .5))} {f(h * .08)} {f(5 * (r.random() - .5))} {f(h * (.12 + .14 * r.random()))}", "none", "#fff" if k % 2 else "#4f6a70", 5, .28)
    g = a.v(*green)
    top = [(left[-2][0], left[-2][1] + h * .06)] + [(x + (t - .5) * w * .5, y - h * (1.02 + .06 * r.random())) for t in (.1, .35, .6, .9)] + [(right[-2][0], right[-2][1] + h * .06)]
    low = [(top[0][0] + (top[-1][0] - top[0][0]) * k / 6, top[0][1] + h * (.13 if k % 2 else .05)) for k in range(6, -1, -1)]
    a.path(smooth(top) + " L" + smooth(low)[1:] + " Z", g)
    for i in range(len(top) - 1):
        for k in range(4):
            t = k / 4 + .1
            px, py = top[i][0] + (top[i + 1][0] - top[i][0]) * t, top[i][1] + (top[i + 1][1] - top[i][1]) * t
            q = w * (.055 + .035 * r.random())
            a.dot(px, py + q * .4, q, g)
            a.dot(px - q * .25, py + q * .1, q * .35, "#fff", .18)
    for k in range(int(w / 34)):
        px = x + (r.random() - .5) * w * .8
        q = w * (.03 + .03 * r.random())
        a.dot(px, y - h * (.1 + .6 * r.random()), q * 1.3, g, .92, q * .8)


def cloud(a, x, y, s, o=.9, c="#fff"):
    a.add(f'<g opacity="{o}" fill="{c}"><ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(90 * s)}" ry="{f(24 * s)}"/><circle cx="{f(x - 38 * s)}" cy="{f(y - 14 * s)}" r="{f(27 * s)}"/><circle cx="{f(x + 4 * s)}" cy="{f(y - 28 * s)}" r="{f(36 * s)}"/><circle cx="{f(x + 46 * s)}" cy="{f(y - 12 * s)}" r="{f(25 * s)}"/></g>')


def sea(a, y, h, top="#5fd0d8", low="#1f8fae"):
    a.rect(-10, y, 2420, h, a.v(top, low))
    for k in range(80):
        t = a.r.random()
        a.rect(a.r.random() * 2400, y + 6 + t * (h - 10), 24 + 70 * t, 2.5 + 2 * t, "#fff", 2, .16 + .22 * a.r.random())


def far_range(a, *rows):
    for y, amp, c, c2, step in rows:
        a.hills(y, amp, a.v(c, c2), step)


# ---- 0 Songkhla --------------------------------------------------------------------------------------------------

def songkhla_far(a):
    far_range(a, (612, 60, "#a9d3e6", "#cfe9ee", 260))
    sea(a, SEA - 20, 460)
    # Koh Nu and Koh Maew, the mouse and the cat island, as the story tells it
    g, d = a.v("#59b98a", "#2d8f86"), "#2d8f86"
    a.path("M430 640 Q440 560 500 548 L506 512 L536 540 Q580 520 624 540 L654 512 L660 552 Q760 560 830 610 Q880 600 900 576 Q914 566 918 580 Q910 622 850 640 Z", g)
    a.path("M528 582 q14 12 28 0 M592 582 q14 12 28 0 M566 598 l8 7 8 -7", "none", "#1d6c6c", 5, .6)
    a.path("M1500 640 Q1506 588 1550 578 Q1546 548 1572 546 Q1594 550 1590 572 Q1640 562 1690 600 Q1720 618 1726 640 Z", g)
    a.path("M1726 636 q50 6 78 -22", "none", d, 7)
    a.path("M1540 604 q10 9 20 0", "none", "#1d6c6c", 4, .6)
    a.dot(1504, 626, 5, "#1d6c6c", .7)
    for x, s in ((1080, 1), (1960, .7), (260, .6)):
        a.path(f"M{x - 40 * s} {668 - 10 * s} q{40 * s} {22 * s} {80 * s} 0 l{-12 * s} {20 * s} h{-56 * s} Z", "#e8504f")
        a.path(f"M{x} {660 - 6 * s} v{-74 * s} l{44 * s} {62 * s} Z M{x - 5 * s} {654} v{-58 * s} l{-30 * s} {52 * s} Z", "#fff8ea")


def floodlight(a):
    """what was drawn last stays bright at night"""
    a.shine(f'<g opacity=".72">{a.day[-1]}</g>')


def mermaid(a, x, y, s=1.0):
    """the golden lady of the sea on her rock (own drawing)"""
    a.add(f'<g transform="translate({x} {y}) scale({s})">'
          '<path d="M-190 0 Q-196 -70 -120 -92 Q-90 -132 -10 -124 Q70 -136 110 -92 Q190 -78 196 0 Z" fill="#6d6480"/><path d="M-190 0 Q-196 -70 -120 -92 Q-90 -132 -10 -124 Q70 -136 110 -92 Q190 -78 196 0 Z" fill="url(#side)"/>'
          '<path d="M-150 -50 Q-120 -80 -84 -72 M-20 -98 Q30 -112 70 -92 M96 -58 Q130 -66 150 -40" stroke="#a79fc0" stroke-width="7" fill="none" stroke-linecap="round" opacity=".7"/>'
          f'<g fill="url(#goldv)" stroke="#a86a1c" stroke-width="3" stroke-linejoin="round"><path d="M-34 -178 Q60 -190 108 -128 Q146 -84 176 -96 Q214 -132 222 -92 Q236 -100 246 -82 Q226 -56 184 -62 Q140 -48 96 -76 Q60 -104 -20 -112 Q-66 -120 -62 -156 Q-54 -174 -34 -178 Z"/>'
          '<path d="M-62 -160 Q-70 -230 -44 -262 Q-20 -276 4 -262 Q26 -230 10 -176 Q-20 -160 -62 -160 Z"/>'
          '<path d="M-4 -252 Q44 -262 34 -316 M-50 -248 Q-84 -230 -74 -186" fill="none" stroke="#a86a1c" stroke-width="24" stroke-linecap="round"/><path d="M-4 -252 Q44 -262 34 -316 M-50 -248 Q-84 -230 -74 -186" fill="none" stroke="#eab84e" stroke-width="18" stroke-linecap="round"/>'
          '<path d="M-20 -374 C-70 -374 -78 -318 -66 -280 C-78 -226 -70 -190 -48 -170 Q-20 -164 -8 -190 Q-14 -230 14 -262 Q36 -290 38 -330 Q30 -374 -20 -374 Z" fill="#c98a2a"/><path d="M-60 -300 Q-68 -220 -44 -182 M-44 -290 Q-54 -220 -30 -180" fill="none" opacity=".6"/></g>'
          '<ellipse cx="-12" cy="-318" rx="34" ry="37" fill="#ffe08f"/><path d="M-48 -314 Q-50 -362 -10 -364 Q26 -360 24 -316 Q14 -344 -8 -346 Q-34 -344 -48 -314 Z" fill="#c98a2a"/><g transform="translate(-34 -352)" fill="#fff4c4"><circle r="9"/><circle cx="11" cy="-7" r="7"/><circle cx="-10" cy="8" r="7"/></g><path d="M-32 -314 q7 -7 14 0 M-4 -314 q7 -7 14 0" stroke="#7a4715" stroke-width="3.5" fill="none" stroke-linecap="round"/><path d="M-17 -298 q7 6 14 0" stroke="#7a4715" stroke-width="3" fill="none" stroke-linecap="round"/>'
          + "".join(f'<path d="M{20 + (k % 6) * 21 - (k // 6) * 6} {-158 + (k // 6) * 17 + (k % 6) * 9} q9 11 18 0" stroke="#a86a1c" stroke-width="2.6" fill="none" opacity=".7"/>' for k in range(18)) +
          '<path d="M-52 -240 Q-56 -210 -46 -192 M20 -168 Q70 -160 96 -128" stroke="#fff8d8" stroke-width="6" fill="none" stroke-linecap="round" opacity=".85"/></g>')
    floodlight(a)


def songkhla(a):
    a.path("M-10 742 Q300 716 640 736 T1300 730 T1900 738 T2410 726 V1090 H-10 Z", a.v("#ffe9bd", "#f4cb8a"))
    for y, o in ((736, .95), (752, .5)):
        a.path(f"M-10 {y} Q300 {y - 26} 640 {y - 6} T1300 {y - 12} T1900 {y - 4} T2410 {y - 16}", "none", "#fff", 9, o)
    for k in range(60):
        a.dot(a.r.random() * 2400, 776 + 86 * a.r.random(), 3 + 3 * a.r.random(), "#dba75e", .5, 2)
    a.palm(150, 868, 420, -50, 1.15)
    a.palm(330, 868, 330, 60, .95)
    mermaid(a, 610, 860, 1.12)
    # the cat and the mouse of the two islands
    for x, c, d, cat in ((1850, "#ffb35c", "#e8853a", 1), (2030, "#b8bfd6", "#8d95b5", 0)):
        g = a.v(c, d)
        a.rect(x - 70, 846, 140, 26, "#cdbbe0", 8)
        a.rect(x - 70, 846, 140, 7, "#fff", 4, .6)
        a.dot(x, 806, 50, g, 1, 48)
        a.dot(x, 814, 30, "#fff4df", .9, 34)
        if cat:
            a.path(f"M{x - 50} 748 L{x - 46} 690 L{x - 12} 714 H{x + 12} L{x + 46} 690 L{x + 50} 748 Z", g)
            a.path(f"M{x + 44} 820 q46 -6 34 -56", "none", d, 15)
        else:
            a.dot(x - 42, 714, 27, g)
            a.dot(x + 42, 714, 27, g)
            a.dot(x - 42, 714, 15, "#ffb3c7")
            a.dot(x + 42, 714, 15, "#ffb3c7")
            a.path(f"M{x + 44} 838 q50 6 46 -34", "none", "#ffb3c7", 6)
        a.dot(x, 748, 54, g, 1, 47)
        a.path(f"M{x - 30} 744 q9 -13 18 0 M{x + 12} 744 q9 -13 18 0", "none", "#4a2a3a", 5)
        a.path(f"M{x - 7} 758 h14 l-7 7 Z", "#ff6f8d")
        a.path(f"M{x - 10} 770 q5 7 10 0 q5 7 10 0", "none", "#4a2a3a", 3.4)
        for s in (-1, 1):
            a.dot(x + s * 34, 764, 9, "#ff7f8e", .5, 6)
            a.path(f"M{x + s * 24} 760 l{s * 34} -6 M{x + s * 24} 767 l{s * 34} 3", "none", "#4a2a3a", 2, .5)
            a.dot(x + s * 22, 846, 17, g, 1, 11)
    # a painted korlae boat
    a.add('<g transform="translate(196 158) scale(.62)">')
    a.path("M2010 792 Q2020 846 2080 856 H2300 Q2370 846 2392 778 Q2360 806 2300 810 H2090 Q2040 810 2010 792 Z", a.v("#e8504f", "#a82d47"))
    a.path("M2016 806 Q2040 822 2090 824 H2300 Q2356 820 2386 796", "none", "#ffd45e", 7)
    for k in range(9):
        a.path(f"M{2072 + k * 28} 838 l12 -9 12 9 -12 9 Z", "#46c2b8" if k % 2 else "#ffd45e")
    a.path("M2210 808 V640 M2210 648 L2300 780 H2210 Z", "#fff8ea", "#7a4b34", 5)
    a.add("</g>")
    # beach umbrella
    a.path("M1190 866 L1224 690", "none", "#fff", 8)
    a.path("M1100 726 Q1130 640 1228 648 Q1320 664 1336 756 Q1220 690 1100 726 Z", a.g(*[(k / 6, "#ff6f7d" if k % 2 else "#fff6e6") for k in range(7)], x2=1, y2=.2))
    a.promenade()
    for x in (60, 960, 1300, 2330):
        a.lamppost(x, 872, 200)


# ---- 1 Penang ------------------------------------------------------------------------------------------------------

def penang_far(a):
    far_range(a, (560, 150, "#a7cfe0", "#c9e6ea", 220), (600, 120, "#7fbfae", "#a8d9cc", 180))
    sea(a, 610, 480, "#79d6d6", "#2b9cb5")
    # the long bridge over the strait
    a.rect(-10, 588, 2420, 9, "#fff6ea")
    a.rect(-10, 597, 2420, 5, "#8b86a8")
    for k in range(30):
        a.rect(k * 84 + 10, 600, 9, 34, "#d9cfe2")
    for x in (1010, 1390):
        a.path(f"M{x - 20} 630 L{x - 8} 420 H{x + 8} L{x + 20} 630 Z", a.v("#fff", "#d6cbe4"))
        a.rect(x - 16, 520, 32, 8, "#e3d8ee")
        for k in range(1, 9):
            for s in (-1, 1):
                a.path(f"M{x} {424 + k * 5} L{x + s * k * 22} 590", "none", "#fff", 2, .8)
        a.lamp_at(x, 420, 34, "#ff8f7a")
    for k in range(40):
        a.lamp_at(k * 62 + 14, 584, 15)
    a.path("M420 668 h150 l-18 26 h-120 Z", "#fff")
    a.rect(446, 640, 90, 28, "#ffd45e", 5)
    a.rect(500, 620, 20, 22, "#e8504f")


def penang(a):
    a.hills(640, 110, a.v("#5fc58a", "#2f8f6e"), 190, bumps=60)
    a.path("M1240 740 Q1500 470 1720 500 Q1960 520 2140 740 Z", a.v("#5cc27e", "#2b8a62"))
    for k in range(26):
        t = a.r.random()
        a.dot(1330 + 720 * t, 720 - 190 * math.sin(math.pi * t) + 70 * a.r.random(), 26 + 14 * a.r.random(), a.v("#66cd88", "#2b8a62"))
    pagoda(a, 1716, 640, 190, 7, 58, roof=("#ffb14a", "#d9553f"))
    for x, w, h in ((1500, 150, 74), (1910, 150, 80)):
        pagoda(a, x, 690, w, 1, h, roof=("#ff8a4a", "#b83a3a"))
    pal = (("#8fd6cf", "#4fae ad".replace(" ", ""), "#d9694a", "#c8453a"), ("#ffc3b3", "#f08f83", "#c85a48", "#2f7f78"), ("#ffe19a", "#f2b84e", "#d9694a", "#33658a"),
           ("#b9c7f2", "#7f93d6", "#b8504f", "#8a3f5e"), ("#c9e8a8", "#8cc06a", "#d9694a", "#a8413a"), ("#ffb7cf", "#ea7ba2", "#c85a48", "#3b6f8f"))
    for k, (x, w, h) in enumerate(((-20, 214, 350), (194, 206, 390), (400, 214, 356), (614, 206, 400))):
        shophouse(a, x, 872, w, h, *pal[k][:2], roof=pal[k][2], door=pal[k][3])
    for k, (x, w, h) in enumerate(((1950, 214, 366), (2164, 246, 400))):
        shophouse(a, x, 872, w, h, *pal[k + 4][:2], roof=pal[k + 4][2], door=pal[k + 4][3])
    # wall picture: two children on a bicycle
    a.rect(822, 640, 6, 232, "#e0bfa0")
    a.path("M828 872 V600 H1010 V872 Z", a.v("#fff0dc", "#ecd0ae"))
    a.rect(820, 592, 198, 14, "#d9694a", 4)
    a.add('<g fill="none" stroke="#3b4a6a" stroke-width="6" stroke-linecap="round"><circle cx="876" cy="806" r="32"/><circle cx="964" cy="806" r="32"/><path d="M876 806 L904 756 H946 L964 806 M904 756 L920 806 L946 756 M946 756 l-4 -20 h16 M896 756 h18"/></g>'
          '<circle cx="912" cy="694" r="21" fill="#ffd9b8"/><path d="M890 692 Q892 668 914 670 Q936 672 934 694 Q914 678 890 692 Z" fill="#4e3b40"/><path d="M896 750 Q894 716 912 714 Q930 716 928 748 Z" fill="#e8504f"/><path d="M922 726 L950 738" stroke="#ffd9b8" stroke-width="9" stroke-linecap="round"/><path d="M905 696 q4 -5 8 0 M918 696 q4 -5 8 0 M910 704 q5 5 10 0" stroke="#4a2a3a" stroke-width="2.6" fill="none"/>'
          '<circle cx="872" cy="716" r="17" fill="#ffd9b8"/><path d="M853 714 Q856 694 874 696 Q892 698 890 716 Q872 704 853 714 Z" fill="#5d3a3a"/><path d="M862 762 Q860 734 873 732 Q886 734 886 760 Z" fill="#ffc64d"/>')
    a.lanterns(-10, 560, 420, 520, 7, 40)
    a.lanterns(420, 520, 1000, 590, 9, 44, 1, ("#e63950", "#ffb53a"))
    a.lanterns(1880, 560, 2410, 500, 9, 44, 1, ("#e63950", "#ffb53a"))
    # flower trishaw
    a.add('<g transform="translate(1560 868)"><path d="M-104 -56 Q-112 -112 -40 -116 L20 -112 L36 -54 Z" fill="#e8504f"/><path d="M-112 -118 Q-96 -196 -26 -190 Q30 -186 40 -134 Q-34 -164 -112 -118 Z" fill="#ffc64d"/><path d="M-112 -118 Q-34 -164 40 -134" stroke="#fff" stroke-width="7" fill="none" stroke-dasharray="3 11" stroke-linecap="round"/><path d="M36 -60 L104 -100 L132 -36 M104 -100 l-6 -24 h22" stroke="#33658a" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M-92 -58 H30" stroke="url(#gold)" stroke-width="10"/>'
          + "".join(f'<g transform="translate({x} -36)"><circle r="36" fill="none" stroke="#3a2a4a" stroke-width="6"/><circle r="6" fill="url(#gold)"/>' + "".join(f'<path d="M0 0 V-34" stroke="#b9b0cc" stroke-width="2" transform="rotate({t})"/>' for t in range(0, 360, 30)) + '</g>' for x in (-66, 6, 132)) + '</g>')
    for k in range(11):
        hibiscus(a, 1452 + k * 14, 762 - 10 * math.sin(k), 13, ("#ff5d86", "#fff", "#ffd045")[k % 3])
    a.lamp_at(1540, 690, 60)
    a.promenade()
    for x in (1100, 1400, 1840):
        a.lamppost(x, 872, 200)


# ---- 2 Ipoh ------------------------------------------------------------------------------------------------------------

def ipoh_far(a):
    far_range(a, (600, 120, "#b9cfe6", "#d5e6ee", 200))
    for x, w, h in ((160, 260, 260), (420, 220, 200), (700, 260, 310), (980, 220, 220), (1260, 280, 280), (1560, 230, 220), (1840, 280, 330), (2120, 240, 230), (2360, 220, 290)):
        karst(a, x, 720, w, h, ("#bfd0d8", "#9dbcc0"), ("#8fcfae", "#6bb39a"))
    a.rect(-10, 690, 2420, 400, a.v("#a8dcb8", "#7cc49a"))


def station(a, x, y):
    """the white railway station"""
    w = 760
    wall = ("#fffdf6", "#eedcc4")
    a.rect(x, y - 190, w, 190, a.v(*wall))
    for k in range(17):
        cx = x + 22 + k * 43
        if 270 < cx - x < 480:
            continue
        arch(a, cx, y - 76, 30, 76, "#8a6a86", "#ffc46a")
        arch(a, cx + 2, y - 164, 26, 58, "#6f93b0", "#ffd98a")
    a.rect(x - 8, y - 92, w + 16, 9, "#fff", 3)
    a.rect(x - 8, y - 200, w + 16, 14, "#fff", 4)
    for k in range(38):
        a.rect(x + 4 + k * 20, y - 212, 11, 13, "#fff", 2)
    m = x + w / 2
    a.rect(m - 118, y - 270, 236, 270, a.v(*wall))
    a.rect(m - 126, y - 280, 252, 14, "#fff", 4)
    arch(a, m - 52, y - 148, 104, 148, "#fff")
    arch(a, m - 44, y - 140, 88, 140, "#7a5577", "#ffb95a")
    for s in (-1, 1):
        arch(a, m + s * 86 - 20, y - 108, 40, 108, "#8a6a86", "#ffc46a")
        arch(a, m + s * 86 - 16, y - 236, 32, 70, "#6f93b0", "#ffd98a")
    arch(a, m - 18, y - 244, 36, 72, "#6f93b0", "#ffd98a")
    a.rect(m - 66, y - 326, 132, 50, a.v(*wall))
    for k in range(4):
        arch(a, m - 56 + k * 30, y - 318, 20, 38, "#6f93b0", "#ffd98a")
    a.rect(m - 74, y - 334, 148, 11, "#fff", 4)
    dome(a, m, y - 332, 62, "#fff8ea", "#dcb98a", 34)
    for s in (-1, 1):
        for px, r, h in ((m + s * 106, 24, 282), (m + s * (w / 2 - 26), 30, 214)):
            a.rect(px - r, y - h - 34, 2 * r, 38, a.v(*wall))
            arch(a, px - 9, y - h - 28, 18, 30, "#6f93b0", "#ffd98a")
            dome(a, px, y - h - 32, r, "#fff8ea", "#dcb98a", 18)
    a.rect(x, y - 270, w, 270, "url(#foot)", o=.5)


def ipoh(a):
    for x, w, h in ((1500, 330, 470), (2020, 460, 580), (1730, 300, 420), (2300, 330, 420), (60, 330, 400), (1240, 260, 300)):
        karst(a, x, 800, w, h, ("#e6dfd6", "#8fa39c"))
    # a cave temple in the big rock
    a.path("M1910 800 Q1900 600 2020 590 Q2130 600 2126 800 Z", a.v("#4a3558", "#7a4a5e"))
    a.shine('<ellipse cx="2018" cy="740" rx="150" ry="150" fill="url(#halo)" opacity=".8"/>')
    pagoda(a, 2018, 800, 120, 2, 52, roof=("#ffb14a", "#c8453a"))
    for k in range(5):
        a.rect(1960 - k * 7, 800 + k * 14, 116 + k * 14, 15, "#fff1dc" if k % 2 == 0 else "#e6c9a8")
    a.rect(-10, 800, 1910, 80, a.v("#8bd08a", "#4fa56e"))
    a.rect(2130, 800, 280, 80, a.v("#8bd08a", "#4fa56e"))
    station(a, 200, 846)
    # clock tower
    x = 1330
    a.rect(x - 34, 610, 68, 250, a.v("#fff4de", "#e8c79c"))
    a.rect(x - 42, 602, 84, 12, "#fff", 4)
    a.rect(x - 42, 700, 84, 9, "#fff", 4)
    a.dot(x, 660, 25, GOLD)
    a.dot(x, 660, 20, "#fffdf4")
    a.path(f"M{x} 660 V646 M{x} 660 L{x + 10} 666", "none", "#4a2a3a", 3.4)
    a.shine(f'<circle cx="{x}" cy="660" r="20" fill="#fff0b8"/>')
    arch(a, x - 13, 730, 26, 56, "#8a6a86", "#ffc46a")
    a.rect(x - 34, 610, 68, 250, "url(#side)")
    a.path(f"M{x - 44} 604 L{x} 540 L{x + 44} 604 Z", a.v("#e8705a", "#b8453f"))
    a.path(f"M{x} 542 v-26", "none", "#e0a840", 4)
    # the old lane with paper umbrellas and lanterns
    for k, (px, w, h, c) in enumerate(((1510, 190, 250, ("#ffd9a8", "#f0a86a")), (1700, 186, 280, ("#a8e0d6", "#62b8ae")))):
        shophouse(a, px, 872, w, h, *c, roof="#b8504f", door=("#2f7f78", "#a8413a")[k])
    a.lanterns(1460, 640, 1910, 610, 8, 34, .9, ("#e63950", "#ffb53a"))
    for k, (ux, uy, c) in enumerate(((1500, 540, "#ff7a9a"), (1610, 500, "#ffd045"), (1720, 520, "#46c2b8"), (1830, 486, "#ff9a4a"))):
        a.path(f"M{ux - 48} {uy} Q{ux - 40} {uy - 44} {ux} {uy - 48} Q{ux + 40} {uy - 44} {ux + 48} {uy} Q{ux + 32} {uy - 10} {ux + 16} {uy} Q{ux} {uy - 10} {ux - 16} {uy} Q{ux - 32} {uy - 10} {ux - 48} {uy} Z", c)
        a.path(f"M{ux} {uy - 48} V{uy + 22} M{ux} {uy - 48} Q{ux - 14} {uy - 26} {ux - 16} {uy} M{ux} {uy - 48} Q{ux + 14} {uy - 26} {ux + 16} {uy}", "none", "#7a3f3a", 2.4, .6)
    # railway along the whole town; the train itself moves, see Scene
    a.rect(-10, 848, 2420, 22, "#c9a988")
    for k in range(87):
        a.rect(k * 28, 852, 14, 13, "#8a5a48", 2)
    a.rect(-10, 852, 2420, 4, "#8d95b5")
    a.tree(110, 850, 1.0)
    a.tree(1240, 852, .8, "#ffc36a", "#e8853a")
    a.promenade()
    for x in (1000, 1460, 2210):
        a.lamppost(x, 872, 200)


# ---- 3 Cameron Highlands ------------------------------------------------------------------------------------------------

def cameron_far(a):
    far_range(a, (430, 170, "#b5cfe8", "#d3e6f0", 260), (520, 150, "#93c3cf", "#bfe0dc", 210), (620, 130, "#74b9a5", "#a3d6bf", 180))
    for x, y, s in ((300, 470, 1.6), (900, 540, 2.0), (1500, 500, 1.7), (2100, 560, 1.9)):
        cloud(a, x, y, s, .55)
    a.rect(-10, 640, 2420, 440, "#8ccfa5")


def tea(a, pts, base, c1, c2, rows=9, gap=20, clip=""):
    """a hill with rows of tea bushes"""
    d = smooth(pts)
    i = f"t{len(a.defs)}"
    full = f"{d} L{f(pts[-1][0])} {base} L{f(pts[0][0])} {base} Z"
    a.defs.append(f'<clipPath id="{i}"><path d="{full}"/></clipPath>')
    a.path(full, a.v(c1, c2))
    s = ""
    for k in range(rows):
        q = [(x, y + 14 + k * gap * (1 + k * .07)) for x, y in pts]
        e = smooth(q)
        s += f'<path d="{e}" fill="none" stroke="#1f7a4c" stroke-width="{f(gap * .52)}" opacity=".38"/><path d="{e}" transform="translate(0 {f(-gap * .34)})" fill="none" stroke="#e2ff9e" stroke-width="{f(gap * .3)}" stroke-dasharray="{f(gap * .9)} {f(gap * .16)}" stroke-linecap="round" opacity=".50"/>'
    a.add(f'<g clip-path="url(#{i})">{s}</g>')


def cameron(a):
    tea(a, [(-60, 560), (260, 450), (620, 520), (980, 640), (1300, 700)], 1000, "#a5dd6d", "#3f9f5c", 14, 21)
    tea(a, [(1000, 690), (1400, 560), (1800, 440), (2160, 480), (2460, 580)], 1000, "#b5e573", "#45a660", 15, 21)
    tea(a, [(-60, 720), (300, 690), (800, 640), (1240, 660), (1700, 730), (2460, 700)], 1000, "#8fd262", "#2f8f58", 11, 22)
    # half-timbered tea house
    x, y = 330, 800
    a.rect(x, y - 150, 330, 150, a.v("#fffaf0", "#f0dcc0"))
    a.path(f"M{x - 26} {y - 146} L{x + 60} {y - 262} H{x + 270} L{x + 356} {y - 146} Z", a.v("#d9694a", "#8f3a3f"))
    for k in range(6):
        a.path(f"M{x - 10 + k * 6} {y - 160 - k * 16} H{x + 340 - k * 6}", "none", "#7d2f33", 2, .35)
    for gx in (x + 70, x + 260):
        a.path(f"M{gx - 62} {y - 146} L{gx} {y - 250} L{gx + 62} {y - 146} Z", "#fffaf0")
        a.path(f"M{gx - 72} {y - 140} L{gx} {y - 260} L{gx + 72} {y - 140}", "none", "#7a3a32", 11)
        a.path(f"M{gx} {y - 240} V{y - 146} M{gx - 40} {y - 180} H{gx + 40} M{gx - 30} {y - 146} L{gx} {y - 180} L{gx + 30} {y - 146}", "none", "#6b4038", 6)
        a.win(gx - 17, y - 176, 34, 26, frame="#6b4038", chance=1)
    for k in range(9):
        a.rect(x + 2 + k * 40, y - 146, 7, 146, "#6b4038")
    a.rect(x, y - 84, 330, 7, "#6b4038")
    for k in range(8):
        if k in (3, 4):
            continue
        a.win(x + 13 + k * 40, y - 72, 25, 44, chance=1, frame="#6b4038")
    arch(a, x + 136, y - 74, 58, 74, "#a8413a", "#ffb95a")
    a.rect(x + 284, y - 300, 30, 70, "#a86a5a")
    a.rect(x, y - 150, 330, 150, "url(#side)")
    for k in range(4):
        a.bush(x + 20 + k * 96, y + 8, .55, "#5cc27e", "#25805e", ("#ff5d86", "#fff", "#ffd045", "#ff8a4a")[k])
    a.lamp_at(x + 165, y - 90, 70)
    # strawberry house
    x, y = 1900, 846
    a.path(f"M{x} {y} V{y - 96} Q{x + 190} {y - 230} {x + 380} {y - 96} V{y} Z", "#e8fbff", o=.82)
    a.path(f"M{x} {y} V{y - 96} Q{x + 190} {y - 230} {x + 380} {y - 96} V{y} M{x + 95} {y} V{y - 146} M{x + 190} {y} V{y - 163} M{x + 285} {y} V{y - 146} M{x} {y - 96} H{x + 380} M{x} {y - 48} H{x + 380}", "none", "#fff", 6)
    for r_ in range(2):
        for k in range(13):
            px, py = x + 22 + k * 28, y - 14 - r_ * 48
            a.dot(px, py - 10, 14, "#4fb36a", 1, 9)
            a.path(f"M{px} {py + 9} q-11 -9 -7 -16 q7 -5 14 0 q4 7 -7 16 Z", "#f2364f")
    a.shine(f'<path d="M{x} {y} V{y - 96} Q{x + 190} {y - 230} {x + 380} {y - 96} V{y} Z" fill="#ffb0a0" opacity=".45"/>')
    # a very big strawberry
    a.add('<g transform="translate(1812 852)"><path d="M0 0 C-92 -46 -86 -150 0 -132 C86 -150 92 -46 0 0 Z" fill="url(#bs)"/><path d="M-62 -130 L-24 -158 L0 -134 L26 -160 L64 -128 L30 -112 L0 -122 L-30 -112 Z" fill="#3aa56b"/><path d="M0 -136 q-2 -22 12 -30" stroke="#2f8f58" stroke-width="8" fill="none" stroke-linecap="round"/>'
          + "".join(f'<ellipse cx="{sx}" cy="{sy}" rx="3.4" ry="5" fill="#ffe08a"/>' for sx, sy in ((-44, -96), (-20, -104), (8, -104), (36, -98), (-50, -72), (50, -72), (-34, -44), (34, -44), (-14, -26), (14, -24)))
          + '<circle cx="-20" cy="-68" r="8" fill="#4a1525"/><circle cx="20" cy="-68" r="8" fill="#4a1525"/><circle cx="-23" cy="-71" r="3" fill="#fff"/><circle cx="17" cy="-71" r="3" fill="#fff"/><path d="M-9 -58 q9 10 18 0" stroke="#4a1525" stroke-width="4" fill="none" stroke-linecap="round"/><ellipse cx="-36" cy="-58" rx="9" ry="6" fill="#ffb3c0" opacity=".8"/><ellipse cx="36" cy="-58" rx="9" ry="6" fill="#ffb3c0" opacity=".8"/></g>')
    a.defs.append('<radialGradient id="bs" cx=".35" cy=".3" r=".9"><stop offset="0" stop-color="#ff7f8c"/><stop offset=".5" stop-color="#f2364f"/><stop offset="1" stop-color="#b3163a"/></radialGradient>')
    # a wind wheel on the hill
    a.path("M1486 640 L1502 500 H1538 L1554 640 Z", a.v("#fff6e6", "#e6c9a8"))
    a.path("M1494 504 L1520 466 L1546 504 Z", "#d9694a")
    a.win(1510, 540, 20, 26, chance=1)
    a.path("M1520 506 L1470 456 M1520 506 L1570 456 M1520 506 L1470 556 M1520 506 L1570 556", "none", "#fffaf0", 9)
    a.dot(1520, 506, 8, GOLD)
    for x, y, s in ((150, 846, 1), (230, 852, .7), (2385, 850, .9)):
        a.tree(x, y, s)
    a.promenade()
    for x in (720, 1000, 1400):
        a.lamppost(x, 872, 200)


# ---- 4 Genting ------------------------------------------------------------------------------------------------------------

def genting_far(a):
    far_range(a, (520, 150, "#b9c3ea", "#dcdff2", 240), (610, 130, "#8fb3cf", "#c4dbe4", 200))
    for k in range(17):
        cloud(a, k * 150 + 40 * a.r.random(), 690 + 60 * a.r.random(), 1.9 + a.r.random(), .85, "#fdfbff")
    a.rect(-10, 730, 2420, 350, "#eef0fb")


def hotel(a, x, y, w, h, cols, n=7, m=11):
    """a tower with rainbow panels"""
    a.rect(x, y - h, w, h, "#fff6ea")
    cw, ch = (w - 12) / n, (h - 26) / m
    for i in range(m):
        for k in range(n):
            c = cols[(i + k * 2) % len(cols)] if (i * 3 + k) % 4 != 1 else "#fff6ea"
            a.rect(x + 6 + k * cw, y - h + 18 + i * ch, cw - 3, ch - 3, c, 2)
            a.win(x + 6 + k * cw + cw * .2, y - h + 18 + i * ch + ch * .28, cw * .56, ch * .42, "#5f7fae", 1, chance=.62)
    a.rect(x - 5, y - h - 6, w + 10, 16, GOLD, 4)
    a.rect(x, y - h, w, h, "url(#side)")


def genting(a):
    a.path("M-10 760 Q200 640 460 690 Q760 560 1180 600 Q1600 520 1980 620 Q2220 600 2410 700 V1090 H-10 Z", a.v("#58b98a", "#256f62"))
    for k in range(70):
        t = a.r.random()
        a.dot(2400 * t, 700 + 90 * a.r.random() - 60 * math.sin(math.pi * t), 22 + 20 * a.r.random(), a.v("#5cc590", "#2a7a68"))
    pagoda(a, 330, 780, 170, 9, 54, roof=("#ff8f4a", "#c23a3a"))
    pal = ("#ff6f7d", "#ffb14a", "#ffe066", "#6fd08c", "#56b8e0", "#8f7ae0")
    hotel(a, 1000, 700, 170, 430, pal, 6, 13)
    hotel(a, 1160, 700, 210, 520, pal[2:] + pal[:2], 7, 15)
    hotel(a, 1360, 700, 170, 400, pal[4:] + pal[:4], 6, 12)
    # grand hotel with gold roof
    a.rect(700, 480, 250, 260, a.v("#fff4de", "#e8c79c"))
    for i in range(7):
        for k in range(8):
            a.win(714 + k * 29, 498 + i * 32, 18, 22, "#7fa3c8", 3, chance=.8)
    a.path("M680 484 L720 420 H930 L970 484 Z", GOLD)
    dome(a, 825, 424, 46, "#ffe49a", "#c98a2a", 30, False)
    a.rect(700, 480, 250, 260, "url(#side)")
    # indoor park dome and roller coaster
    a.path("M1500 780 Q1510 640 1660 636 Q1810 640 1820 780 Z", a.v("#c9b8ff", "#7f6ad0"))
    for k in range(5):
        a.path(f"M{1530 + k * 65} 780 Q{1560 + k * 50} 650 1660 636", "none", "#fff", 3, .5)
    a.shine('<path d="M1500 780 Q1510 640 1660 636 Q1810 640 1820 780 Z" fill="#a88aff" opacity=".55"/>')
    d = "M1440 846 C1500 846 1520 640 1600 580 C1680 530 1700 700 1770 740 C1840 780 1850 560 1950 560 C2050 560 2030 700 1960 700 C1890 700 1900 560 2020 600 C2140 640 2160 800 2260 846"
    for x, y in ((1520, 760), (1580, 600), (1660, 590), (1740, 716), (1830, 712), (1950, 562), (2080, 640), (2160, 740)):
        a.path(f"M{x} {y} L{x - 12} 860 M{x} {y} L{x + 12} 860", "none", "#fff", 5, .8)
    a.path(d, "none", "#d83a5e", 13)
    a.path(d, "none", "#ffd45e", 5)
    a.shine(f'<path d="{d}" fill="none" stroke="#ff7a9a" stroke-width="7" opacity=".9" stroke-dasharray="4 16" stroke-linecap="round"/>')
    for k, t in enumerate((0, 1, 2)):
        a.rect(1572 + t * 34, 566 - t * 6 + (0 if t < 2 else 8), 30, 24, ("#46c2b8", "#ffd045", "#46c2b8")[k], 7)
    # wheel stand (the wheel itself turns, see Scene)
    a.path("M1960 590 L1880 868 M1960 590 L2040 868", "none", "#fff", 13)
    a.path("M1960 590 L1880 868 M1960 590 L2040 868", "none", "#8f7ae0", 5)
    # cable car: two masts
    for x, y in ((560, 470), (1000, 260)):
        a.rect(x - 9, y, 18, 420, a.g((0, "#fff"), (1, "#b9b0d6"), x2=1, y2=0))
        a.rect(x - 44, y - 6, 88, 13, "#8f7ae0", 5)
    a.path("M-10 520 Q280 520 560 474 Q800 400 1000 264 Q1080 230 1180 214", "none", "#5a4f7a", 4)
    a.path("M-10 790 H2410 V870 H-10 Z", a.v("#69c78e", "#3a8f70"))
    for x in (90, 180, 470, 560, 1010, 1400, 2080):
        a.path(f"M{x - 36} 868 L{x} 756 L{x + 36} 868 Z M{x - 30} 826 L{x} 724 L{x + 30} 826 Z M{x - 22} 786 L{x} 700 L{x + 22} 786 Z", a.v("#4fb389", "#1f6b62"))
    a.promenade()
    for x in (660, 960, 1450, 1900):
        a.lamppost(x, 872, 200)


# ---- 5 Batu Caves -------------------------------------------------------------------------------------------------------

def batu_far(a):
    far_range(a, (590, 140, "#b5d3dd", "#d2e8ea", 220), (660, 90, "#8fcbb0", "#b3dec8", 180))
    a.rect(-10, 680, 2420, 400, "#9fd8b2")


def batu(a):
    for x, w, h in ((180, 460, 560), (560, 480, 690), (1000, 560, 800), (1440, 560, 770), (1860, 480, 640), (2260, 440, 540)):
        karst(a, x, 860, w, h, ("#efe4d6", "#a39c94"))
    # cave mouth
    a.path("M960 420 Q940 250 1080 210 Q1240 170 1350 240 Q1440 310 1420 420 Q1300 440 1190 430 Q1060 440 960 420 Z", a.v("#2f2140", "#6b3f5e"))
    a.shine('<ellipse cx="1190" cy="370" rx="250" ry="130" fill="url(#halo)" opacity=".9"/>')
    for k in range(11):
        x = 985 + k * 40
        a.path(f"M{x - 11} {262 - 34 * math.sin(math.pi * k / 10)} l11 {40 + 30 * a.r.random()} l11 {-40} Z", "#c9b8a6", o=.9)
    # rainbow steps
    cols = ("#ff6f7d", "#ff9f5a", "#ffd45e", "#7fd68a", "#56c2d6", "#6f8fe8", "#b07ae0", "#ff8fc0")
    n = 46
    for k in range(n):
        t = k / n
        y, w = 868 - 452 * t, 560 - 330 * t
        h = 452 / n + 1
        for j in range(4):
            a.rect(1190 - w / 2 + j * w / 4, y - h, w / 4 + .6, h, cols[(k // 3 + j * 2) % 8])
        a.rect(1190 - w / 2, y - h, w, 2.6, "#fff", o=.55)
    for j in range(5):
        a.path(f"M{1190 - 280 + j * 140} 868 L{1190 - 115 + j * 57.5} 416", "none", "#fff7e6", 11 if j in (0, 4) else 7)
        a.path(f"M{1190 - 280 + j * 140} 868 L{1190 - 115 + j * 57.5} 416", "none", "#e0a840", 3)
        for q in range(7):
            t = q / 7
            a.lamp_at((1190 - 280 + j * 140) * (1 - t) + (1190 - 115 + j * 57.5) * t, (868 * (1 - t) + 416 * t) - 6, 30 - 14 * t)
    # the great golden statue, simplified
    a.add('<g transform="translate(700 868)"><path d="M-104 0 V-54 H104 V0 Z" fill="#e8504f"/><path d="M-112 -54 H112 V-68 H-112 Z M-112 0 H112 V-12 H-112 Z" fill="url(#gold)"/>' + "".join(f'<path d="M{x} -14 q14 -34 28 0 Z" fill="#ffd45e"/>' for x in range(-92, 80, 32))
          + '<g fill="url(#goldv)" stroke="#a86a1c" stroke-width="3" stroke-linejoin="round"><path d="M-56 -68 Q-66 -210 -52 -300 H52 Q66 -210 56 -68 Z"/><path d="M-66 -290 Q-78 -400 -54 -444 Q0 -470 54 -444 Q78 -400 66 -290 Q0 -266 -66 -290 Z"/><path d="M-60 -432 Q-104 -392 -100 -330 Q-96 -292 -62 -286 L-54 -306 Q-76 -318 -72 -346 L-50 -390 Z"/><path d="M56 -436 Q100 -420 98 -366 Q96 -332 84 -318 L64 -330 Q74 -352 66 -378 Z"/>'
          '<ellipse cy="-490" rx="40" ry="46"/><path d="M-44 -506 Q-48 -560 -26 -580 L-18 -604 L-10 -590 L0 -636 L10 -590 L18 -604 L26 -580 Q48 -560 44 -506 Q0 -528 -44 -506 Z"/><path d="M104 -68 V-640 M92 -640 Q104 -700 116 -640 Q104 -622 92 -640 Z" stroke-width="3"/></g><path d="M104 -68 V-640" stroke="#eab84e" stroke-width="9"/>'
          '<path d="M-20 -492 q8 -7 16 0 M6 -492 q8 -7 16 0 M-10 -468 q10 8 21 0" stroke="#7a4715" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M-6 -506 h14" stroke="#e8294a" stroke-width="5" stroke-linecap="round"/>'
          '<path d="M-44 -430 Q0 -380 44 -430 M-50 -418 Q0 -344 50 -418" stroke="#fff4c4" stroke-width="7" fill="none" stroke-dasharray="2 9" stroke-linecap="round"/><path d="M-60 -300 Q0 -278 60 -300 L58 -276 Q0 -254 -58 -276 Z" fill="#e8504f" stroke="#a86a1c" stroke-width="3"/><path d="M-30 -270 Q-36 -160 -28 -76 M0 -262 V-76 M30 -270 Q36 -160 28 -76" stroke="#a86a1c" stroke-width="4" fill="none" opacity=".6"/><path d="M-46 -250 Q-54 -160 -46 -84" stroke="#fff8d8" stroke-width="7" fill="none" stroke-linecap="round" opacity=".8"/></g>')
    floodlight(a)
    # gopuram, the colourful gate
    x, y = 1720, 868
    a.rect(x - 150, y - 150, 300, 150, a.v("#ffe9c4", "#f0b87a"))
    arch(a, x - 44, y - 122, 88, 122, "#7a3f5e", "#ffb95a")
    for s in (-1, 1):
        for k in range(2):
            a.rect(x + s * (74 + k * 44) - 11, y - 140, 22, 140, ("#46c2b8", "#ff6f7d")[k], 5)
            a.rect(x + s * (74 + k * 44) - 15, y - 146, 30, 11, GOLD, 3)
    for k in range(5):
        w, ty = 300 - k * 44, y - 150 - (k + 1) * 58
        a.path(f"M{x - w / 2} {ty + 58} L{x - w / 2 + 20} {ty + 6} H{x + w / 2 - 20} L{x + w / 2} {ty + 58} Z", a.v(cols[(k * 2 + 1) % 8], cols[(k * 2) % 8]))
        a.rect(x - w / 2 + 12, ty, w - 24, 11, GOLD, 3)
        m = max(3, 8 - k)
        for i in range(m):
            px = x - w / 2 + 30 + (w - 60) * i / (m - 1)
            a.path(f"M{f(px - 9)} {ty + 56} v-24 q9 -20 18 0 v24 Z", cols[(i + k * 3 + 3) % 8])
            a.dot(px, ty + 28, 6, "#ffe3cc")
            a.path(f"M{f(px - 6)} {ty + 24} l6 -9 6 9 Z", GOLD)
        for s in (-1, 1):
            a.lamp_at(x + s * (w / 2 - 14), ty + 6, 26)
    a.path(f"M{x - 52} {y - 440} Q{x - 44} {y - 490} {x} {y - 492} Q{x + 44} {y - 490} {x + 52} {y - 440} Z", a.v("#ff9f5a", "#d9553f"))
    for k in range(3):
        a.path(f"M{x - 28 + k * 28} {y - 486} v-22", "none", "#e0a840", 5)
        a.dot(x - 28 + k * 28, y - 500, 7, GOLD)
    a.palm(1990, 868, 360, 40)
    a.palm(2150, 868, 280, -30, .9)
    a.palm(300, 868, 330, -44)
    a.palm(430, 868, 250, 34, .85)
    a.promenade()
    for x_ in (180, 540, 880, 1500, 2320):
        a.lamppost(x_, 872, 200)


# ---- 6 Kuala Lumpur --------------------------------------------------------------------------------------------------------

def kl_far(a):
    far_range(a, (540, 120, "#c3cdea", "#dfe4f2", 240))
    r = a.r
    x = -20
    while x < 2420:
        w, h = 50 + 60 * r.random(), 110 + 260 * r.random() ** 1.6
        c = ("#b3bfe6", "#c4b9e2", "#a9cbe0", "#d3bfe0")[r.randrange(4)]
        a.rect(x, 760 - h, w, h + 330, a.v(c, "#d9e2f0"), 5)
        for i in range(int(h / 22)):
            for k in range(int(w / 16)):
                a.win(x + 6 + k * 16, 770 - h + i * 22, 9, 12, "#eaf2fb", 1, chance=.35)
        x += w + 8 * r.random()


def twin(a, x, y, h, w=118):
    """one of the twin towers"""
    g = a.g((0, "#8fa3c4"), (.28, "#f4f8ff"), (.55, "#c3d0e6"), (1, "#6f7fa8"), x2=1, y2=0)
    parts = ((1.0, 0, .60), (.88, .60, .74), (.74, .74, .84), (.56, .84, .91), (.36, .91, .955))
    for q, lo, hi in parts:
        ww, ty, by = w * q, y - h * hi, y - h * lo
        a.path(f"M{f(x - ww / 2)} {f(by)} V{f(ty + 6)} Q{f(x)} {f(ty - 5)} {f(x + ww / 2)} {f(ty + 6)} V{f(by)} Z", g)
        n = max(2, int((by - ty) / 13))
        for i in range(n):
            yy = ty + 10 + i * (by - ty - 8) / n
            a.path(f"M{f(x - ww / 2 + 2)} {f(yy)} Q{f(x)} {f(yy - 6)} {f(x + ww / 2 - 2)} {f(yy)}", "none", "#4f618f", 4.4, .55)
            a.path(f"M{f(x - ww / 2)} {f(yy + 5)} Q{f(x)} {f(yy - 1)} {f(x + ww / 2)} {f(yy + 5)}", "none", "#fff", 2, .8)
            a.shine(f'<path d="M{f(x - ww / 2 + 3)} {f(yy)} Q{f(x)} {f(yy - 6)} {f(x + ww / 2 - 3)} {f(yy)}" fill="none" stroke="#fff1c9" stroke-width="4.4" opacity="{f(.62 + .3 * a.r.random())}"/>')
        for j in (-.3, 0, .3):
            a.path(f"M{f(x + ww * j)} {f(ty + 4)} V{f(by)}", "none", "#fff", 2, .35)
    ty = y - h * .955
    a.path(f"M{f(x - w * .12)} {f(ty)} L{f(x - 3)} {f(ty - h * .055)} H{f(x + 3)} L{f(x + w * .12)} {f(ty)} Z", "#e4ecfa")
    a.dot(x, ty - h * .06, 8, "#f4f8ff")
    a.path(f"M{f(x)} {f(ty - h * .06)} V{f(ty - h * .15)}", "none", "#dfe8f8", 5)
    a.lamp_at(x, ty - h * .15, 46)
    a.shine(f'<ellipse cx="{f(x)}" cy="{f(y - h * .5)}" rx="{w * 1.3}" ry="{f(h * .56)}" fill="url(#halo)" opacity=".26"/>')


def kl(a):
    # the slim giant with its spire
    a.path("M560 800 L574 330 L606 262 L628 150 L650 270 L684 340 L700 800 Z", a.g((0, "#7fa8c8"), (.45, "#e4f2fb"), (.5, "#a9cbe0"), (1, "#5f83ad"), x2=1, y2=0))
    for k in range(10):
        a.path(f"M{566 + k} {760 - k * 44} L630 {730 - k * 44} L{694 - k} {760 - k * 44}", "none", "#fff", 3, .55)
        a.shine(f'<path d="M{566 + k} {760 - k * 44} L630 {730 - k * 44} L{694 - k} {760 - k * 44}" fill="none" stroke="#a8e4ff" stroke-width="4" opacity=".85"/>')
    a.path("M628 152 V64", "none", "#e4f2fb", 6)
    a.lamp_at(628, 66, 40, "#ffb0a0")
    # KL tower
    x = 1748
    a.path(f"M{x - 30} 860 L{x - 13} 420 H{x + 13} L{x + 30} 860 Z", a.g((0, "#fff"), (.5, "#eadff0"), (1, "#a897c4"), x2=1, y2=0))
    a.path(f"M{x - 22} 424 L{x - 70} 350 Q{x - 74} 312 {x - 44} 296 H{x + 44} Q{x + 74} 312 {x + 70} 350 L{x + 22} 424 Z", a.v("#fff4de", "#d9a86a"))
    for k in range(3):
        a.rect(x - 66 + k * 4, 316 + k * 20, 132 - k * 8, 10, "#5f7fae", 4)
        a.shine(f'<rect x="{x - 66 + k * 4}" y="{316 + k * 20}" width="{132 - k * 8}" height="10" rx="4" fill="{("#ff9ac0", "#ffd98a", "#9ae0ff")[k]}"/>')
    a.path(f"M{x - 44} 298 Q{x} 262 {x + 44} 298 Z", GOLD)
    a.path(f"M{x - 10} 278 L{x - 3} 170 H{x + 3} L{x + 10} 278 Z", "#e8504f")
    a.path(f"M{x} 172 V112", "none", "#fff", 5)
    a.lamp_at(x, 112, 34, "#ff9a8a")
    # the twins
    twin(a, 1072, 800, 700)
    twin(a, 1328, 800, 700)
    a.rect(1128, 462, 144, 22, a.v("#f4f8ff", "#8fa3c4"), 4)
    a.path("M1200 484 L1140 590 M1200 484 L1260 590", "none", "#c3d0e6", 8)
    for k in range(9):
        a.win(1134 + k * 15, 467, 10, 11, "#5f7fae", 1, chance=1)
    # park
    a.path("M-10 780 Q300 740 700 770 Q1200 730 1700 770 Q2100 744 2410 770 V880 H-10 Z", a.v("#79d08a", "#3a9a68"))
    for x, s in ((820, .8), (900, 1), (985, .7), (1420, .75), (1500, 1), (1580, .8), (500, .7), (1660, .6)):
        a.tree(x, 852, s)
    # moorish court building with a clock tower and copper domes
    x, y, w = 1830, 866, 580
    a.rect(x, y - 170, w, 170, a.v("#f0a07a", "#c8694f"))
    for k in range(6):
        a.rect(x, y - 150 + k * 26, w, 5, "#fff0dc", o=.55)
    for k in range(13):
        arch(a, x + 10 + k * 45, y - 74, 33, 74, "#fff0dc")
        arch(a, x + 15 + k * 45, y - 68, 23, 68, "#7a4a5e", "#ffc46a")
        arch(a, x + 12 + k * 45, y - 156, 28, 60, "#fff0dc")
        arch(a, x + 16 + k * 45, y - 151, 20, 52, "#6f7fa8", "#ffd98a")
    a.rect(x - 6, y - 182, w + 12, 15, "#fff0dc", 4)
    tx = x + 230
    a.rect(tx - 38, y - 400, 76, 400, a.v("#f5ab85", "#c8694f"))
    for k in range(9):
        a.rect(tx - 38, y - 380 + k * 42, 76, 6, "#fff0dc", o=.6)
    a.dot(tx, y - 330, 29, GOLD)
    a.dot(tx, y - 330, 23, "#fffdf4")
    a.path(f"M{tx} {y - 330} v-16 M{tx} {y - 330} l11 6", "none", "#4a2a3a", 4)
    a.shine(f'<circle cx="{tx}" cy="{y - 330}" r="23" fill="#fff0b8"/>')
    arch(a, tx - 17, y - 280, 34, 70, "#7a4a5e", "#ffc46a")
    a.rect(tx - 46, y - 412, 92, 15, "#fff0dc", 4)
    dome(a, tx, y - 410, 44, "#ffb07a", "#b5583a", 34)
    for q in (-1, 1):
        a.rect(tx + q * 128 - 27, y - 262, 54, 262, a.v("#f5ab85", "#c8694f"))
        arch(a, tx + q * 128 - 12, y - 240, 24, 50, "#7a4a5e", "#ffc46a")
        a.rect(tx + q * 128 - 33, y - 272, 66, 12, "#fff0dc", 4)
        dome(a, tx + q * 128, y - 270, 32, "#ffb07a", "#b5583a", 24)
    a.rect(x, y - 170, w, 170, "url(#foot)", o=.7)
    # rose mosque by the lake
    x, y = 210, 866
    a.rect(x - 200, y - 110, 400, 110, a.v("#ffd6d6", "#ea9fa8"))
    for k in range(9):
        arch(a, x - 192 + k * 43, y - 84, 32, 84, "#fff1f0")
        arch(a, x - 187 + k * 43, y - 78, 22, 78, "#a85a7a", "#ffc4a0")
    a.rect(x - 206, y - 122, 412, 14, "#fff1f0", 4)
    a.rect(x - 84, y - 168, 168, 50, a.v("#ffe0de", "#efabb0"))
    for k in range(6):
        arch(a, x - 78 + k * 27, y - 158, 18, 36, "#a85a7a", "#ffc4a0")
    dome(a, x, y - 166, 92, "#ffb3bd", "#d9718a", 36, False)
    for k in range(-2, 3):
        a.path(f"M{x + k * 36} {y - 168} Q{x + k * 32} {y - 224} {x} {y - 256}", "none", "#fff", 3, .5)
    for q in (-1, 1):
        dome(a, x + q * 140, y - 120, 38, "#ffb3bd", "#d9718a", 20, False)
    mx = x + 236
    a.path(f"M{mx - 15} {y} L{mx - 11} {y - 380} H{mx + 11} L{mx + 15} {y} Z", a.v("#ffe6e4", "#efabb0"))
    for k in range(3):
        a.rect(mx - 19, y - 160 - k * 100, 38, 10, GOLD, 4)
        a.lamp_at(mx, y - 166 - k * 100, 34)
    dome(a, mx, y - 380, 17, "#ffb3bd", "#d9718a", 22)
    a.promenade()
    for x_ in (760, 960, 1200, 1440, 1790):
        a.lamppost(x_, 872, 200)


# ---- near layer: flowers and small things at the edge of the road ------------------------------------------------------------

FLOWERS = (("#ff5d86", "#fff"), ("#ff4d6d", "#ffd045"), ("#ff8a4a", "#fff"), ("#fff", "#ff5d86"), ("#b48af0", "#fff"), ("#ff9a3c", "#ffd045"), ("#ff2f4f", "#ffd045"))


def near(p):
    """drawn at y 750..1080 of the picture; only decorations, the road is one picture for all"""
    a = Art(p + 50)
    c = FLOWERS[p]
    for x, s in ((60, 1.1), (190, .9), (330, 1.15), (560, .8), (1880, .85), (2060, 1.1), (2200, .95), (2330, 1.1)):
        a.bush(x, 950, s, *(("#5cd08a", "#1f8a62") if p != 4 else ("#5cc5a0", "#1f7a70")), flowers=c[0], n=7)
    for k in range(26):
        x = a.r.random()
        x = 30 + 560 * x if k % 2 else 1840 + 530 * x
        hibiscus(a, x, 904 + 40 * a.r.random(), 15 + 11 * a.r.random(), c[k // 2 % 2])
    return a


def road():
    """1200 x 170, repeats"""
    a = Art(3)
    a.rect(0, 0, 1200, 170, a.v("#7a6a8f", "#4f4468"))
    a.rect(0, 0, 1200, 20, "#fff3df")
    for k in range(30):
        a.rect(k * 40, 0, 20, 20, "#e8504f" if k % 2 else "#f3c65f")
    a.rect(0, 19, 1200, 6, "#3d2f55", o=.5)
    for k in range(5):
        a.rect(30 + k * 240, 88, 130, 11, "#ffe9b0", 5)
    for k in range(90):
        a.rect(a.r.random() * 1190, 30 + 134 * a.r.random(), 5, 2, "#fff", 1, .12)
    a.rect(0, 160, 1200, 4, "#f3c65f", o=.8)
    return a


FAR = (songkhla_far, penang_far, ipoh_far, cameron_far, genting_far, batu_far, kl_far)
MID = (songkhla, penang, ipoh, cameron, genting, batu, kl)


def picture(p, layer):
    a = Art(p * 10 + (1 if layer == "far" else 2))
    (FAR if layer == "far" else MID)[p](a)
    return a
