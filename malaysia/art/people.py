"""The travelling family: four invented chibi figures as puppets (body, head with three faces, waving arm), drawn from nothing but code.

One sheet for each place: 4 columns (dad, mum, son, daughter) of 340 px; rows: body, open eyes, laughing, blinking (340 px each), arm (260 px).
In a cell the feet are at y=330, the neck of a head at y=276, the shoulder of the arm at y=200; the middle is x=170.
"""
import math

from kit import GOLD

CELL, ARM = 340, 260
LINE = "#4a2a3a"
WHO = ("dad", "mum", "son", "girl")
SKIN = ("#ffe3cc", "#f7c5a2")
HAIR = {"dad": ("#4b3a44", "#231a26"), "mum": ("#6b4038", "#33191c"), "son": ("#4e3b40", "#241a22"), "girl": ("#5d3a3a", "#2c171c")}
NECK = {"dad": 176, "mum": 170, "son": 150, "girl": 142}          # height of the neck above the feet

DEFS = f'''<radialGradient id="skin" cx=".45" cy=".35" r=".8"><stop offset="0" stop-color="#fff0e0"/><stop offset=".6" stop-color="{SKIN[0]}"/><stop offset="1" stop-color="{SKIN[1]}"/></radialGradient>
<linearGradient id="eye" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b1420"/><stop offset=".55" stop-color="#6b3424"/><stop offset="1" stop-color="#d98a4a"/></linearGradient>
<radialGradient id="blush"><stop offset="0" stop-color="#ff7f8e" stop-opacity=".75"/><stop offset="1" stop-color="#ff7f8e" stop-opacity="0"/></radialGradient>
<linearGradient id="straw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff0bd"/><stop offset="1" stop-color="#e2ae5c"/></linearGradient>
<pattern id="batikT" width="44" height="44" patternUnits="userSpaceOnUse"><rect width="44" height="44" fill="#138086"/><g fill="none" stroke="#f3c65f" stroke-width="2"><path d="M22 6 C30 12 30 20 22 24 C14 20 14 12 22 6 Z M0 28 C8 34 8 42 0 46 M44 28 C36 34 36 42 44 46"/></g><circle cx="22" cy="15" r="2.6" fill="#ffe9b0"/><circle cx="4" cy="12" r="2.4" fill="#7fe0d2"/><circle cx="36" cy="34" r="2.4" fill="#7fe0d2"/></pattern>
<pattern id="batikP" width="40" height="40" patternUnits="userSpaceOnUse"><rect width="40" height="40" fill="#f2627d"/><g fill="#ffd9a0"><circle cx="20" cy="12" r="3.4"/><circle cx="20" cy="26" r="3.4"/><circle cx="13" cy="19" r="3.4"/><circle cx="27" cy="19" r="3.4"/></g><circle cx="20" cy="19" r="2.6" fill="#b3224d"/><circle cx="0" cy="38" r="2.6" fill="#ffc0cb"/><circle cx="40" cy="38" r="2.6" fill="#ffc0cb"/></pattern>'''


def grad(i, c):
    return f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c[0]}"/><stop offset="1" stop-color="{c[1]}"/></linearGradient>'


for _w in WHO:
    DEFS += grad(f"h{_w}", HAIR[_w])


def eyes(who, mood):
    """around (0, 0) = middle of the face"""
    d, out = 44, ""
    big = {"dad": .86, "mum": 1.0, "son": 1.0, "girl": 1.08}[who]
    for s in (-1, 1):
        x = s * d
        if mood == "open":
            lash = f'<path d="M{s * 17} -13 l{s * 9} -7 M{s * 19} -5 l{s * 9} -3" stroke="#2b1420" stroke-width="4" stroke-linecap="round"/>' if who in ("mum", "girl") else ""
            out += (f'<g transform="translate({x} 8) scale({big})"><ellipse rx="17.5" ry="23" fill="url(#eye)"/><ellipse cy="9" rx="11" ry="9" fill="#ffc27a" opacity=".45"/><circle cx="-6" cy="-9" r="7.2" fill="#fff"/><circle cx="6.5" cy="8" r="3.6" fill="#fff" opacity=".9"/>'
                    f'<path d="M-19 -13 Q0 -31 19 -13" fill="none" stroke="#2b1420" stroke-width="5.5" stroke-linecap="round"/>{lash}</g>')
        elif mood == "joy":
            out += f'<path d="M{x - 19} 14 Q{x} -14 {x + 19} 14" fill="none" stroke="#2b1420" stroke-width="7" stroke-linecap="round"/>'
        else:
            out += f'<path d="M{x - 18} 9 Q{x} 24 {x + 18} 9" fill="none" stroke="#2b1420" stroke-width="6" stroke-linecap="round"/>'
        w = 5.5 if who in ("dad", "son") else 3.6
        up = -30 if mood == "open" else -34
        out += f'<path d="M{x - 15} {up + (3 if s > 0 else 0)} Q{x} {up - 9} {x + 15} {up + (0 if s > 0 else 3)}" fill="none" stroke="{HAIR[who][1]}" stroke-width="{w}" stroke-linecap="round" opacity=".85"/>'
        out += f'<ellipse cx="{s * 68}" cy="38" rx="21" ry="14" fill="url(#blush)"/>'
    if mood == "joy":
        out += '<path d="M-23 36 Q0 41 23 36 Q21 68 0 69 Q-21 68 -23 36 Z" fill="#a82d47"/><path d="M-13 59 Q0 47 13 59 Q8 68 0 68 Q-8 68 -13 59 Z" fill="#ff8f9c"/><path d="M-19 38 Q0 43 19 38 L18 44 Q0 49 -18 44 Z" fill="#fff"/>'
    elif mood == "open":
        out += '<path d="M-15 41 Q0 56 15 41" fill="none" stroke="#a83a4c" stroke-width="5" stroke-linecap="round"/>'
        if who in ("son", "girl"):
            out += '<path d="M-12 43 Q0 47 12 43 Q9 58 0 58 Q-9 58 -12 43 Z" fill="#c23b54"/>'
    else:
        out += '<path d="M-12 42 Q0 53 12 42" fill="none" stroke="#a83a4c" stroke-width="5" stroke-linecap="round"/>'
    out += '<path d="M-3 28 q3 3 6 0" stroke="#e39a7c" stroke-width="3.4" fill="none" stroke-linecap="round"/>'
    if who == "dad":
        out += f'<g fill="#fff" fill-opacity=".16" stroke="#3b2430" stroke-width="5"><rect x="-74" y="-18" width="58" height="50" rx="20"/><rect x="16" y="-18" width="58" height="50" rx="20"/><path d="M-16 2 Q0 -6 16 2" fill="none"/></g><path d="M-64 -6 l14 -8 M26 -6 l14 -8" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".8"/>'
    return out


def hair_back(who):
    h = f"url(#h{who})"
    if who == "mum":
        return f'<path d="M-104 -20 C-124 40 -126 92 -100 128 C-84 146 -62 132 -52 112 L52 112 C62 132 84 146 100 128 C126 92 124 40 104 -20 Z" fill="{h}"/><path d="M-104 40 Q-112 88 -92 122 M104 40 Q112 88 92 122" stroke="#a8705a" stroke-width="5" fill="none" opacity=".6" stroke-linecap="round"/>'
    if who == "girl":
        plait = "".join(f'<ellipse cx="{s * (104 + k * 3)}" cy="{32 + k * 22}" rx="{17 - k * 1.5}" ry="14" fill="{h}"/>' for s in (-1, 1) for k in range(4))
        bows = "".join(f'<g transform="translate({s * 114} 120)"><path d="M0 0 C-22 -16 -24 12 0 2 C24 12 22 -16 0 0 Z" fill="#ff5d86"/><circle r="5" fill="{GOLD}"/><path d="M-6 6 Q-10 22 -2 26 Q8 24 6 6 Z" fill="{h}"/></g>' for s in (-1, 1))
        return f'<ellipse cy="-6" rx="108" ry="98" fill="{h}"/>{plait}{bows}'
    return f'<ellipse cy="-14" rx="105" ry="92" fill="{h}"/>'


def hair_front(who):
    h, shine = f"url(#h{who})", '<path d="M-62 -66 Q-20 -92 34 -80" stroke="#fff" stroke-width="9" fill="none" stroke-linecap="round" opacity=".28"/>'
    if who == "dad":
        return f'<path d="M-104 -2 C-112 -70 -70 -116 -4 -116 C66 -116 112 -72 104 0 C98 -22 90 -38 78 -46 C40 -36 0 -44 -28 -66 C-44 -48 -76 -42 -88 -36 C-98 -26 -100 -14 -104 -2 Z" fill="{h}"/><path d="M-30 -112 Q-6 -134 22 -116" fill="{h}"/>{shine}'
    if who == "son":
        return f'<path d="M-104 4 C-114 -66 -72 -114 0 -114 C72 -114 114 -66 104 4 C98 -14 92 -26 84 -34 L66 -20 L54 -46 L30 -22 L14 -50 L-10 -22 L-26 -48 L-50 -20 L-66 -42 L-84 -20 C-94 -18 -100 -10 -104 4 Z" fill="{h}"/><path d="M-8 -110 Q-2 -138 22 -136 Q12 -124 20 -110 Z" fill="{h}"/>{shine}'
    if who == "mum":
        return f'<path d="M-106 26 C-118 -62 -74 -118 0 -118 C74 -118 118 -62 106 26 C100 34 92 30 92 18 C94 -22 74 -52 22 -72 C-4 -44 -58 -34 -86 -8 C-94 4 -92 20 -94 28 C-98 34 -104 32 -106 26 Z" fill="{h}"/>{shine}'
    return f'<path d="M-104 16 C-114 -62 -72 -114 0 -114 C72 -114 114 -62 104 16 C100 -2 96 -14 88 -22 C62 -16 32 -18 0 -30 C-32 -18 -62 -16 -88 -22 C-96 -14 -100 -2 -104 16 Z" fill="{h}"/><path d="M-56 -30 Q-50 -48 -40 -56 M56 -30 Q50 -48 40 -56 M0 -34 Q-2 -52 2 -62" stroke="{HAIR[who][1]}" stroke-width="4" fill="none" opacity=".5" stroke-linecap="round"/>{shine}'


def hat(who, place):
    """what they wear on the head"""
    if place == 0:
        if who == "mum":
            return f'<ellipse cy="-62" rx="150" ry="34" fill="url(#straw)" stroke="#b97f35" stroke-width="3"/><path d="M-82 -66 C-82 -136 -40 -150 0 -150 C40 -150 82 -136 82 -66 Q0 -44 -82 -66 Z" fill="url(#straw)" stroke="#b97f35" stroke-width="3"/><path d="M-82 -78 Q0 -54 82 -78 L82 -64 Q0 -40 -82 -64 Z" fill="#f2627d"/><g transform="translate(58 -74)"><circle r="17" fill="#fff"/><circle r="6" fill="#ffce4a"/></g>'
        if who == "dad":
            return '<g transform="translate(0 -66) rotate(-3)"><path d="M-74 0 H74" stroke="#2d1a2a" stroke-width="7"/><rect x="-72" y="-16" width="62" height="38" rx="16" fill="#2d1a3a"/><rect x="10" y="-16" width="62" height="38" rx="16" fill="#2d1a3a"/><path d="M-60 -6 l16 -4 M22 -6 l16 -4" stroke="#8fd8ff" stroke-width="6" stroke-linecap="round" opacity=".8"/></g>'
        if who == "son":
            return cap("#1b8ea6", "#ffd45e")
        return flower(74, -72, "#ff7a9a")
    if place == 1:
        return {"dad": "", "mum": flower(80, -66, "#fff"), "son": cap("#e8504f", "#fff"), "girl": flower(74, -72, "#ffd045")}[who]
    if place == 2:
        return {"dad": fedora("#7a4b34", "#f3c65f"), "mum": flower(80, -66, "#ff7a9a"), "son": cap("#3d6db5", "#ffd45e"), "girl": beret("#e8504f")}[who]
    if place == 3:
        if who in ("mum", "girl"):
            return '<path d="M-138 -40 Q-60 -72 0 -166 Q60 -72 138 -40 Q0 -4 -138 -40 Z" fill="url(#straw)" stroke="#b97f35" stroke-width="3"/><path d="M-92 -58 Q0 -30 92 -58 M-54 -92 Q0 -74 54 -92" stroke="#c98d3f" stroke-width="3" fill="none"/>' + ('<g transform="translate(-70 -48)"><circle r="13" fill="#ff5d7a"/><circle r="4.5" fill="#ffe08a"/></g>' if who == "girl" else "")
        return cap("#3aa56b", "#fff") if who == "son" else fedora("#c99a5b", "#2d7a4c")
    if place == 4:
        c = {"dad": ("#2c4f8a", "#f3c65f"), "mum": ("#fff4e6", "#f2627d"), "son": ("#e8504f", "#fff"), "girl": ("#ff8fb0", "#fff")}[who]
        knit = "".join(f'<path d="M{x} -62 v-20" stroke="{c[0]}" stroke-width="4" opacity=".45"/>' for x in range(-90, 91, 18))
        return f'<circle cy="-156" r="24" fill="{c[1]}"/><path d="M-102 -58 C-108 -130 -56 -152 0 -152 C56 -152 108 -130 102 -58 Q0 -86 -102 -58 Z" fill="{c[0]}"/><path d="M-70 -122 Q0 -142 70 -122" stroke="{c[1]}" stroke-width="8" fill="none" stroke-dasharray="12 9"/><path d="M-108 -56 Q0 -88 108 -56 L106 -34 Q0 -66 -106 -34 Z" fill="{c[1]}"/>{knit}'
    if place == 5:
        return {"dad": "", "mum": jasmine(), "son": cap("#ff9a3c", "#fff"), "girl": jasmine()}[who]
    return {"dad": "", "mum": flower(80, -66, "#e8294a"), "son": cap("#2a3f9d", "#ffd45e"), "girl": '<path d="M-52 -96 L-38 -140 L-18 -112 L0 -152 L18 -112 L38 -140 L52 -96 Q0 -112 -52 -96 Z" fill="url(#gold)" stroke="#b97f35" stroke-width="3" stroke-linejoin="round"/><circle cy="-116" r="7" fill="#e8294a"/>'}[who]


def cap(c, badge):
    return f'<path d="M-104 -46 C-108 -112 -58 -138 0 -138 C58 -138 108 -112 104 -46 Q0 -76 -104 -46 Z" fill="{c}"/><path d="M-90 -58 Q-6 -92 108 -52 Q148 -40 150 -24 Q80 -44 -14 -48 Z" fill="{c}"/><path d="M-90 -58 Q-6 -92 108 -52 Q148 -40 150 -24 Q80 -44 -14 -48 Z" fill="#2a1030" opacity=".22"/><path d="M0 -138 V-74 M-54 -126 Q-66 -90 -62 -62 M54 -126 Q66 -96 62 -70" stroke="#fff" stroke-width="3" opacity=".25" fill="none"/><circle cy="-138" r="8" fill="{badge}"/><path d="M0 -122 l5 11 12 1 -9 8 3 12 -11 -6 -11 6 3 -12 -9 -8 12 -1 Z" fill="{badge}"/><path d="M-76 -100 Q-54 -124 -24 -128" stroke="#fff" stroke-width="8" opacity=".3" fill="none" stroke-linecap="round"/>'


def fedora(c, band):
    return f'<ellipse cy="-62" rx="138" ry="25" fill="{c}"/><path d="M-80 -66 C-84 -132 -56 -148 -26 -140 Q0 -128 26 -140 C56 -148 84 -132 80 -66 Q0 -48 -80 -66 Z" fill="{c}"/><path d="M-81 -82 Q0 -62 81 -82 L80 -64 Q0 -44 -80 -64 Z" fill="{band}"/><path d="M-62 -122 Q-50 -136 -30 -134" stroke="#fff" stroke-width="7" opacity=".3" fill="none" stroke-linecap="round"/>'


def beret(c):
    return f'<path d="M-104 -56 C-122 -112 -52 -150 16 -140 C90 -130 128 -92 98 -56 Q0 -88 -104 -56 Z" fill="{c}"/><path d="M8 -140 q2 -16 12 -18" stroke="{c}" stroke-width="7" stroke-linecap="round" fill="none"/><path d="M-70 -104 Q-40 -126 0 -128" stroke="#fff" stroke-width="8" opacity=".3" fill="none" stroke-linecap="round"/>'


def flower(x, y, c):
    p = "".join(f'<ellipse cy="-15" rx="10" ry="15" fill="{c}" stroke="#fff" stroke-opacity=".5" stroke-width="1.5" transform="rotate({k * 72})"/>' for k in range(5))
    return f'<g transform="translate({x} {y})">{p}<circle r="7" fill="#ffcf4a"/></g>'


def jasmine():
    return "".join(f'<circle cx="{104 * math.sin(math.radians(t)):.0f}" cy="{-10 - 92 * math.cos(math.radians(t)):.0f}" r="9" fill="{"#fff" if k % 3 else "#ff9a3c"}" stroke="#e8c98a" stroke-width="1.5"/>' for k, t in enumerate(range(-60, 61, 10)))


def head(who, mood, place):
    """middle of the face at (0, 0), neck at about y = 92"""
    ears = "" if who == "mum" else '<circle cx="-102" cy="14" r="17" fill="url(#skin)"/><circle cx="102" cy="14" r="17" fill="url(#skin)"/><path d="M-106 8 q8 6 2 14 M106 8 q-8 6 -2 14" stroke="#e39a7c" stroke-width="3" fill="none"/>'
    face = '<path d="M-100 -4 C-102 -70 -60 -98 0 -98 C60 -98 102 -70 100 -4 C98 58 56 92 0 92 C-56 92 -98 58 -100 -4 Z" fill="url(#skin)"/>'
    shade = f'<path d="M-98 -20 C-60 -4 60 -4 98 -20 L96 -44 Q0 -84 -96 -44 Z" fill="#d98a6a" opacity=".22"/>'
    pearls = "".join(f'<circle cx="{s * 96}" cy="42" r="6" fill="#fff" stroke="#e8c98a" stroke-width="2"/>' for s in (-1, 1)) if who == "mum" else ""
    return hair_back(who) + ears + face + shade + eyes(who, mood) + hair_front(who) + pearls + hat(who, place)


def shoe(x, c, s=1):
    return f'<path d="M{x - 23} 0 Q{x - 25} -21 {x - 3} -22 Q{x + 23} -22 {x + 25} -6 L{x + 25} 0 Z" fill="{c}"/><path d="M{x - 24} -5 H{x + 25} V0 H{x - 24} Z" fill="#fff"/>'


def leg(x, top, w=30):
    return f'<path d="M{x - w / 2} {-top} L{x - w / 2 + 2} -14 H{x + w / 2 - 2} L{x + w / 2} {-top} Z" fill="url(#skin)"/>'


def rest_arm(n, sleeve, prop=""):
    """the arm that hangs down at the left of the picture"""
    return f'<path d="M-46 {-n + 22} Q-76 {-n + 50} -70 {-n + 84}" stroke="{SKIN[0]}" stroke-width="25" stroke-linecap="round" fill="none"/>{prop}<circle cx="-70" cy="{-n + 88}" r="14.5" fill="url(#skin)"/><path d="M-42 {-n + 20} Q-64 {-n + 38} -69 {-n + 56}" stroke="{sleeve}" stroke-width="35" stroke-linecap="round" fill="none"/>'


def body(who, place):
    """feet at (0, 0)"""
    n = NECK[who]
    scarf = place == 4
    if who == "dad":
        top = "url(#batikT)" if not scarf else "#31507f"
        bag = f'<path d="M-40 {-n + 14} L44 {-52}" stroke="#7a4b34" stroke-width="8"/><rect x="30" y="-72" width="40" height="36" rx="8" fill="#a8683f"/><path d="M30 -60 h40" stroke="#7a4b34" stroke-width="4"/><circle cx="50" cy="-58" r="4" fill="{GOLD}"/>'
        s = leg(-24, 60) + leg(24, 60) + shoe(-26, "#7a4b34") + shoe(28, "#7a4b34")
        s += f'<path d="M-50 -74 H50 L46 -34 H6 L0 -50 L-6 -34 H-46 Z" fill="#fff0d6"/><path d="M-50 -74 H50 L49 -62 H-49 Z" fill="#d9b98a" opacity=".6"/>'
        s += f'<path d="M-46 {-n + 4} Q0 {-n - 8} 46 {-n + 4} Q60 {-n + 46} 54 -68 Q0 -58 -54 -68 Q-60 {-n + 46} -46 {-n + 4} Z" fill="{top}"/><path d="M-20 {-n - 2} L0 {-n + 26} L20 {-n - 2} L30 {-n + 6} L4 {-n + 38} H-4 L-30 {-n + 6} Z" fill="#fff" opacity=".92"/><path d="M0 {-n + 34} V-62" stroke="#f3c65f" stroke-width="3"/>'
        s += rest_arm(n, top) + bag
    elif who == "mum":
        top = "url(#batikP)" if not scarf else "#fff1e0"
        s = leg(-18, 40, 26) + leg(18, 40, 26) + shoe(-20, "#d9992f") + shoe(22, "#d9992f")
        s += f'<path d="M-38 {-n + 4} Q0 {-n - 8} 38 {-n + 4} Q46 {-n + 40} 34 {-n + 62} Q62 -60 70 -30 Q0 -12 -70 -30 Q-62 -60 -34 {-n + 62} Q-46 {-n + 40} -38 {-n + 4} Z" fill="{top}"/>'
        s += f'<path d="M-34 {-n + 58} Q0 {-n + 70} 34 {-n + 58} L36 {-n + 70} Q0 {-n + 82} -36 {-n + 70} Z" fill="url(#gold)"/><path d="M-69 -38 Q0 -20 69 -38 L70 -30 Q0 -12 -70 -30 Z" fill="url(#gold)"/><path d="M-22 {-n} Q0 {-n + 26} 22 {-n}" fill="url(#skin)"/><path d="M-20 {-n + 2} Q0 {-n + 26} 20 {-n + 2}" stroke="#fff" stroke-width="4" stroke-dasharray="1 6" stroke-linecap="round" fill="none"/>'
        s += rest_arm(n, top)
    elif who == "son":
        top = "#ffc64d" if not scarf else "#e8504f"
        s = leg(-21, 50, 27) + leg(21, 50, 27) + shoe(-23, "#e8504f") + shoe(25, "#e8504f")
        s += f'<path d="M-43 -64 H43 L40 -30 H5 L0 -44 L-5 -30 H-40 Z" fill="#2d4a80"/>'
        s += f'<path d="M-40 {-n + 4} Q0 {-n - 8} 40 {-n + 4} Q52 {-n + 40} 47 -58 Q0 -50 -47 -58 Q-52 {-n + 40} -40 {-n + 4} Z" fill="{top}"/><path d="M-50 -82 Q0 -72 50 -82 L49 -72 Q0 -62 -49 -72 Z" fill="#fff" opacity=".85"/><path d="M-18 {-n + 1} Q0 {-n + 16} 18 {-n + 1}" fill="none" stroke="#fff" stroke-width="6"/>'
        s += rest_arm(n, top) + f'<path d="M-26 {-n + 6} Q-20 -86 -4 -84 M26 {-n + 6} Q20 -86 4 -84" stroke="#4a2a3a" stroke-width="4" fill="none"/><rect x="-24" y="-98" width="48" height="33" rx="8" fill="#4a3550"/><rect x="-24" y="-98" width="48" height="9" rx="4" fill="#cfd6e6"/><circle cy="-81" r="12.5" fill="#cfd6e6"/><circle cy="-81" r="8.5" fill="#22304f"/><circle cx="-3" cy="-84" r="3" fill="#8fd8ff"/>'
    else:
        top = "#fff6f2" if not scarf else "#ff8fb0"
        s = leg(-18, 44, 24) + leg(18, 44, 24) + '<path d="M-30 -20 h24 v-8 h-24 z M6 -20 h24 v-8 h-24 z" fill="#fff"/>' + shoe(-20, "#ff5d86") + shoe(21, "#ff5d86")
        s += f'<path d="M-34 {-n + 4} Q0 {-n - 8} 34 {-n + 4} Q42 {-n + 32} 32 {-n + 48} Q62 -52 68 -34 Q0 -18 -68 -34 Q-62 -52 -32 {-n + 48} Q-42 {-n + 32} -34 {-n + 4} Z" fill="{top}"/><path d="M-32 {-n + 46} Q0 {-n + 56} 32 {-n + 46} Q62 -52 68 -34 Q0 -18 -68 -34 Q-62 -52 -32 {-n + 46} Z" fill="#46c2b8"/>'
        s += "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="#ffe08a"/>' for x, y in ((-40, -46), (-20, -58), (0, -40), (22, -58), (42, -46), (-8, -72), (12, -76))) + f'<path d="M-68 -34 Q-50 -24 -34 -29 Q-17 -18 0 -25 Q17 -18 34 -29 Q50 -24 68 -34" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M-14 {-n + 2} l14 9 14 -9 -2 16 -12 -6 -12 6 Z" fill="#ff5d86"/>'
        s += rest_arm(n, top)
    if scarf:
        c = {"dad": "#f3c65f", "mum": "#f2627d", "son": "#fff", "girl": "#8a6ad9"}[who]
        s += f'<path d="M-44 {-n - 4} Q0 {-n + 20} 44 {-n - 4} L46 {-n + 14} Q0 {-n + 40} -46 {-n + 14} Z" fill="{c}"/><path d="M14 {-n + 20} l24 4 l4 50 l-26 -2 Z" fill="{c}"/><path d="M18 {-n + 58} l24 2" stroke="#4a2a3a" stroke-width="3" opacity=".3"/>'
    if place == 5:
        s += "".join(f'<circle cx="{x}" cy="{-n + 4 + 58 * math.sqrt(max(0, 1 - (x / 40) ** 2)):.0f}" r="7.5" fill="{"#ff9a3c" if k % 2 else "#ffd045"}"/>' for k, x in enumerate(range(-38, 39, 8)))
    return s


def prop(who, place):
    """held in the raised hand; hand at (0, 0), up is up"""
    t = {
        (0, "girl"): '<path d="M-27 -30 Q-30 4 0 6 Q30 4 27 -30 Z" fill="#5fbf6a"/><ellipse cy="-30" rx="27" ry="9" fill="#fff8ea"/><ellipse cy="-30" rx="17" ry="5" fill="#d7f0e6"/><path d="M8 -32 L20 -66" stroke="#ff5d86" stroke-width="5" stroke-linecap="round"/><path d="M-16 -32 q-6 -22 12 -26 q14 4 6 26" fill="#ff9ab5"/>',
        (0, "son"): '<path d="M0 0 V-34" stroke="#c98d3f" stroke-width="6"/><circle cy="-50" r="22" fill="#ff5d5d"/><path d="M-20 -58 Q0 -40 20 -58 M-20 -42 Q0 -60 20 -42" stroke="#fff" stroke-width="5" fill="none"/>',
        (1, "son"): '<path d="M-24 -18 L-14 6 H14 L24 -18 Z" fill="#8fd8ff"/><path d="M-28 -18 Q-20 -56 0 -58 Q20 -56 28 -18 Z" fill="#fff"/><path d="M-20 -30 Q0 -62 4 -56 Q-4 -34 -8 -20 Z" fill="#ff5d86"/><path d="M8 -52 Q22 -40 24 -20 H8 Z" fill="#7bd66f"/><circle cx="2" cy="-60" r="7" fill="#a3123f"/>',
        (1, "girl"): '<path d="M0 0 V-22" stroke="#c98d3f" stroke-width="5"/><g transform="translate(0 -44)"><path d="M0 -26 L22 0 L0 26 L-22 0 Z" fill="#ffd045"/><path d="M0 -26 L22 0 H-22 Z" fill="#e8504f"/><path d="M0 26 q-10 12 2 22" stroke="#46c2b8" stroke-width="4" fill="none"/></g>',
        (2, "dad"): '<path d="M-22 -34 H22 L18 2 Q0 9 -18 2 Z" fill="#fff"/><path d="M22 -28 q17 2 14 15 q-3 11 -17 9" fill="none" stroke="#fff" stroke-width="6"/><ellipse cy="-34" rx="22" ry="7" fill="#c98a55"/><path d="M-19 -17 H19" stroke="#e8504f" stroke-width="5"/><path d="M-8 -46 q-8 -10 0 -20 M8 -46 q-8 -10 0 -20" stroke="#fff" stroke-width="5" fill="none" stroke-linecap="round" opacity=".85"/>',
        (2, "girl"): '<path d="M0 6 V-70" stroke="#8a5a34" stroke-width="5"/><path d="M-46 -48 Q-40 -92 0 -94 Q40 -92 46 -48 Q30 -58 16 -48 Q0 -60 -16 -48 Q-30 -58 -46 -48 Z" fill="#ff7a5c"/><path d="M-16 -48 Q-12 -84 0 -94 Q12 -84 16 -48 Q0 -60 -16 -48 Z" fill="#ffd9a0"/>',
        (3, "mum"): '<path d="M-26 -16 H26 L20 14 H-20 Z" fill="#c98d3f"/><path d="M-26 -16 Q0 -58 26 -16" fill="none" stroke="#a8683f" stroke-width="5"/><circle cx="-13" cy="-20" r="9" fill="#e8294a"/><circle cx="3" cy="-24" r="10" fill="#ff4b5c"/><circle cx="17" cy="-19" r="8" fill="#e8294a"/><path d="M-4 -34 l7 4 7 -4 -3 8 h-8 Z" fill="#3aa56b"/>',
        (3, "girl"): '<path d="M0 2 C-34 -20 -26 -52 0 -48 C26 -52 34 -20 0 2 Z" fill="#f2364f"/><path d="M-18 -46 L-6 -60 L0 -50 L8 -61 L19 -46 L0 -40 Z" fill="#3aa56b"/><g fill="#ffe08a"><circle cx="-10" cy="-32" r="2.6"/><circle cx="8" cy="-34" r="2.6"/><circle cx="0" cy="-22" r="2.6"/><circle cx="-6" cy="-12" r="2.4"/><circle cx="12" cy="-22" r="2.4"/></g>',
        (4, "girl"): '<path d="M0 4 V-30" stroke="#fff" stroke-width="6"/><g fill="#ffb3d1"><circle cx="-16" cy="-46" r="20"/><circle cx="16" cy="-46" r="20"/><circle cy="-64" r="22"/><circle cy="-36" r="18"/></g><circle cx="-8" cy="-66" r="8" fill="#fff" opacity=".6"/>',
        (4, "son"): '<path d="M0 0 V-46" stroke="#8a6ad9" stroke-width="5"/><g transform="translate(0 -62)"><g fill="none" stroke-width="6"><path d="M0 0 L0 -24" stroke="#ff5d86"/><path d="M0 0 L23 -7" stroke="#ffd045"/><path d="M0 0 L14 20" stroke="#46c2b8"/><path d="M0 0 L-14 20" stroke="#ff9a3c"/><path d="M0 0 L-23 -7" stroke="#8fd8ff"/></g><g><circle cy="-24" r="10" fill="#ff5d86"/><circle cx="23" cy="-7" r="10" fill="#ffd045"/><circle cx="14" cy="20" r="10" fill="#46c2b8"/><circle cx="-14" cy="20" r="10" fill="#ff9a3c"/><circle cx="-23" cy="-7" r="10" fill="#8fd8ff"/></g><circle r="6" fill="#fff"/></g>',
        (5, "son"): '<path d="M-6 4 Q-30 -28 -8 -58 Q-2 -62 2 -56 Q-6 -28 12 0 Z" fill="#ffd94a"/><path d="M-6 4 Q-26 -26 -8 -56" stroke="#d9992f" stroke-width="3" fill="none"/><path d="M-10 -56 l2 -10 8 2 0 8 Z" fill="#7a4b34"/>',
        (5, "girl"): '<path d="M-8 -14 C-40 -34 -34 -58 -8 -46 C-6 -70 26 -66 20 -42 C44 -44 40 -16 10 -12 Z" fill="#ff8a2e"/><circle cx="4" cy="-34" r="9" fill="#ffd045"/>',
        (6, "son"): '',
        (6, "dad"): '<path d="M-20 -48 H20 L15 4 H-15 Z" fill="#d99a63"/><path d="M-20 -48 Q-12 -62 0 -56 Q12 -64 20 -48 Z" fill="#fff6e6"/><path d="M-19 -40 H19" stroke="#fff6e6" stroke-width="7"/><path d="M-9 -30 L-6 -4" stroke="#fff" stroke-width="5" opacity=".5" stroke-linecap="round"/>',
        (6, "girl"): '<path d="M0 8 V-66" stroke="#c98d3f" stroke-width="5"/><g fill="#b5653a" stroke="#7a3a22" stroke-width="2"><ellipse cy="-14" rx="12" ry="11"/><ellipse cy="-33" rx="13" ry="11"/><ellipse cy="-52" rx="12" ry="11"/></g><path d="M-6 -56 q4 -4 8 -2 M-7 -37 q4 -4 9 -2" stroke="#ffd9a0" stroke-width="3" fill="none"/>',
    }.get((place, who), "")
    if (place, who) == (6, "son"):
        t = flag(0, 6, .68, 100)
    return t


def flag(x, y, s=1.0, pole=92):
    """Jalur Gemilang: 14 stripes, blue corner, crescent and a star with 14 points"""
    st = "".join(f'<rect y="{k * 3.6:.1f}" width="92" height="3.7" fill="{"#d8203a" if k % 2 == 0 else "#fff"}"/>' for k in range(14))
    star = " ".join(f"{(11 if k % 2 == 0 else 5.6) * math.sin(math.pi * k / 14):.2f},{-(11 if k % 2 == 0 else 5.6) * math.cos(math.pi * k / 14):.2f}" for k in range(28))
    return f'<g transform="translate({x} {y}) scale({s})"><path d="M0 0 V{-pole}" stroke="#d9992f" stroke-width="5" stroke-linecap="round"/><g transform="translate(2 {-pole + 2})">{st}<rect width="46" height="28.8" fill="#1f2f8f"/><path d="M22 4 a10.6 10.6 0 1 0 0 21 a8.6 8.6 0 1 1 0 -21 Z" fill="#ffd21f"/><g transform="translate(29 14.5) scale(.8)"><polygon points="{star}" fill="#ffd21f"/></g></g></g>'


def arm(who, place):
    """raised to the right; shoulder at (0, 0)"""
    c = {"dad": "url(#batikT)", "mum": "url(#batikP)", "son": "#ffc64d", "girl": "#fff6f2"}[who]
    if place == 4:
        c = {"dad": "#31507f", "mum": "#fff1e0", "son": "#e8504f", "girl": "#ff8fb0"}[who]
    return f'<path d="M0 0 Q58 18 92 -26" stroke="{SKIN[0]}" stroke-width="25" stroke-linecap="round" fill="none"/><path d="M-2 0 Q24 11 44 6" stroke="{c}" stroke-width="35" stroke-linecap="round" fill="none"/><g transform="translate(94 -40)">{prop(who, place)}</g><circle cx="94" cy="-36" r="15.5" fill="url(#skin)"/><path d="M86 -46 q-2 -10 3 -12 M96 -50 q1 -9 6 -9 M104 -44 q6 -6 9 -4" stroke="{SKIN[0]}" stroke-width="8" stroke-linecap="round" fill="none"/>'


def sheet(place, common):
    out = ""
    for i, who in enumerate(WHO):
        x = i * CELL + CELL // 2
        out += f'<g transform="translate({x} 330)">{body(who, place)}</g>'
        for k, mood in enumerate(("open", "joy", "blink")):
            out += f'<g transform="translate({x} {(k + 1) * CELL + 184})">{head(who, mood, place)}</g>'
        out += f'<g transform="translate({x} {4 * CELL + 200})">{arm(who, place)}</g>'
    w, h = CELL * 4, CELL * 4 + ARM
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><defs>{common}{DEFS}</defs>{out}</svg>', w, h
