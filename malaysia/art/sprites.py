"""Everything that moves apart from the family: the car, ferris wheel, small effects, local friends and the gold name plates."""
import math

import people
from kit import GOLD
from places import NAMES

INK = "#3a2340"
THAI = ("สงขลา", "ปีนัง", "อีโปห์", "คาเมรอนไฮแลนด์", "เก็นติ้งไฮแลนด์", "ถ้ำบาตู", "กัวลาลัมเปอร์")
NOTE = ("แหลมสมิหลา", "จอร์จทาวน์", "เมืองกาแฟขาว", "ไร่ชาและสตรอว์เบอร์รี", "เมืองบนเมฆ", "บันไดสายรุ้ง", "ตึกแฝดกลางเมือง")

BODY = "M62 392 C52 336 66 300 96 284 L132 268 C150 226 196 142 262 112 C306 92 372 84 452 84 C566 84 650 90 706 118 C760 146 812 208 846 248 L962 268 C1040 282 1078 310 1088 350 L1094 400 C1096 424 1080 436 1056 438 L104 438 C76 436 66 420 62 392 Z"
GLASS = "M182 262 C200 218 238 156 282 136 C322 118 384 114 452 114 C552 114 628 118 680 140 C722 160 768 212 796 252 Z"
WIN = {"w1": "M194 256 C214 214 246 160 288 142 C314 131 342 127 368 126 L368 258 Z",
       "w2": "M386 125 C432 121 490 121 540 124 L552 258 L386 258 Z",
       "w3": "M560 125 C606 127 646 130 672 143 C708 160 748 212 780 254 L572 258 Z"}


def car(full=True):
    clips = "".join(f'<clipPath id="{k}"><path d="{p}"/></clipPath>' for k, p in WIN.items())
    seats = (("girl", 300, 214, .47, "w1", 1), ("son", 462, 206, .50, "w2", 0), ("mum", 610, 208, .43, "w3", 1), ("dad", 716, 222, .36, "w3", 0))
    fam = "".join(f'<g clip-path="url(#{c})"><g transform="translate({x} {y}) scale({s})">{people.head(w, "joy" if j else "open", 1)}</g></g>' for w, x, y, s, c, j in seats) if full else ""
    bags = f'''<g stroke="{INK}" stroke-width="4" stroke-linejoin="round"><path d="M300 84 H640" stroke="#d9992f" stroke-width="9"/>
    <rect x="296" y="18" width="136" height="58" rx="14" fill="#8a5a34"/><path d="M330 18 v58 M398 18 v58" stroke="#f3c65f" stroke-width="8"/><rect x="346" y="4" width="36" height="14" rx="6" fill="none"/>
    <rect x="442" y="32" width="96" height="44" rx="12" fill="#ff7a9a"/><path d="M466 32 v44 M514 32 v44" stroke="#fff" stroke-width="5"/>
    <ellipse cx="592" cy="54" rx="46" ry="23" fill="#fff6e6"/><path d="M560 38 L568 72 M592 31 V77 M624 38 L616 72" stroke="#ff8a4a" stroke-width="8"/></g>
    <g transform="translate(364 12)"><path d="M0 0" /></g>'''
    lace = "".join(f'<path d="M{x} 372 l12 -8 12 8 -12 8 Z" fill="#ffe49a"/>' for x in range(372, 780, 34))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1150 540" width="1150" height="540"><defs>{people_defs()}{clips}
    <linearGradient id="cb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffdf6"/><stop offset=".40" stop-color="#ffeed2"/><stop offset=".60" stop-color="#1fa39a"/><stop offset="1" stop-color="#0c6468"/></linearGradient>
    <linearGradient id="cg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dff6ff"/><stop offset="1" stop-color="#9fdcec"/></linearGradient></defs>
    {bags}
    <path d="{BODY}" fill="url(#cb)" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
    <path d="M250 110 C340 76 600 76 712 120 C640 102 540 98 450 98 C360 98 300 100 250 110 Z" fill="#fff" opacity=".9"/>
    <path d="M70 330 C300 306 800 302 1080 330" fill="none" stroke="{GOLD}" stroke-width="10"/><path d="M70 341 C300 317 800 313 1082 341" fill="none" stroke="#0c6468" stroke-width="3" opacity=".5"/>
    {lace}
    <path d="M66 400 H1094 L1092 414 C1088 430 1076 437 1056 438 L104 438 C80 437 70 424 66 400 Z" fill="#3d2f55"/><path d="M66 400 H1094" stroke="{GOLD}" stroke-width="5"/>
    <path d="{GLASS}" fill="{INK}"/>{"".join(f'<path d="{p}" fill="url(#cg)"/>' for p in WIN.values())}{fam}
    {"".join(f'<path d="{p}" fill="none" stroke="{GOLD}" stroke-width="5"/>' for p in WIN.values())}
    <g fill="#fff" opacity=".28"><path clip-path="url(#w1)" d="M232 130 L262 130 L214 264 L184 264 Z"/><path clip-path="url(#w2)" d="M396 110 L420 110 L372 264 L348 264 Z"/><path clip-path="url(#w3)" d="M748 160 L770 160 L742 264 L720 264 Z"/></g>
    <path d="M376 268 C370 320 372 376 384 398 M560 268 C568 320 568 372 558 398 M800 264 C816 304 812 346 798 398" fill="none" stroke="{INK}" stroke-width="3.5" opacity=".55"/>
    <rect x="402" y="288" width="54" height="11" rx="5.5" fill="{GOLD}" stroke="{INK}" stroke-width="2.5"/><rect x="592" y="288" width="54" height="11" rx="5.5" fill="{GOLD}" stroke="{INK}" stroke-width="2.5"/>
    <path d="M800 246 q32 -18 44 2 l-4 20 h-38 z" fill="#fff6e6" stroke="{INK}" stroke-width="4"/>
    <ellipse cx="1034" cy="316" rx="36" ry="30" fill="#fffbe6" stroke="{GOLD}" stroke-width="7"/><ellipse cx="1034" cy="316" rx="41" ry="35" fill="none" stroke="{INK}" stroke-width="3"/><circle cx="1026" cy="306" r="10" fill="#fff"/>
    <rect x="66" y="298" width="42" height="38" rx="14" fill="#ff4b5c" stroke="{INK}" stroke-width="4"/><rect x="74" y="304" width="14" height="10" rx="5" fill="#fff" opacity=".7"/>
    <path d="M1066 362 q14 14 24 4" stroke="{INK}" stroke-width="5" fill="none" stroke-linecap="round"/><ellipse cx="1000" cy="362" rx="20" ry="11" fill="#ff9aa8" opacity=".7"/>
    <g fill="{INK}"><path d="M146 440 a102 102 0 0 1 204 0 Z"/><path d="M802 440 a102 102 0 0 1 204 0 Z"/></g></svg>''', 1150, 540


def people_defs():
    from kit import COMMON
    return COMMON + people.DEFS


def wheel():
    p = "".join(f'<path d="M0 -14 C-17 -30 -15 -52 0 -56 C15 -52 17 -30 0 -14 Z" fill="#fff6e0" stroke="#b97a22" stroke-width="2.5" transform="rotate({a})"/>' for a in range(0, 360, 45))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-90 -90 180 180" width="180" height="180"><defs>{people_defs()}</defs><circle r="84" fill="#2a2036"/><circle r="84" fill="none" stroke="#4a3d5e" stroke-width="7" stroke-dasharray="13 9"/><circle r="69" fill="none" stroke="#fff" stroke-width="6"/><circle r="61" fill="{GOLD}" stroke="{INK}" stroke-width="3"/>{p}<circle r="14" fill="#ff5d86" stroke="#fff" stroke-width="4"/></svg>', 180, 180


CAB = ("#ff6f7d", "#ffb14a", "#ffe066", "#6fd08c", "#56b8e0", "#8f7ae0")


def ferris():
    """512 px, turns around its middle; the cabins are drawn apart so that they stay upright (cell in bits)"""
    s = ""
    for k in range(12):
        s += f'<path d="M0 0 V-222" stroke="#fff" stroke-width="5" transform="rotate({k * 30})"/><path d="M0 -150 L58 -214" stroke="#d9cff5" stroke-width="3" transform="rotate({k * 30})"/><path d="M0 -150 L-58 -214" stroke="#d9cff5" stroke-width="3" transform="rotate({k * 30})"/>'
    dots = "".join(f'<circle cx="{226 * math.sin(math.radians(a)):.1f}" cy="{-226 * math.cos(math.radians(a)):.1f}" r="6.5" fill="{CAB[(a // 10) % 6]}"/>' for a in range(0, 360, 10))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-256 -256 512 512" width="512" height="512"><defs>{people_defs()}</defs>{s}<circle r="226" fill="none" stroke="#8f7ae0" stroke-width="13"/><circle r="150" fill="none" stroke="#ff8fc0" stroke-width="8"/>{dots}<circle r="34" fill="{GOLD}" stroke="#fff" stroke-width="6"/><path d="M0 -20 l6 13 14 1 -11 9 4 14 -13 -8 -13 8 4 -14 -11 -9 14 -1 Z" fill="#fff"/></svg>', 512, 512


def balloon():
    n, cols, p = 9, ("#ff6f7d", "#ffd45e", "#fff6ea"), ""
    for i in range(n):
        xa, xb = -math.cos(math.pi * i / n) * 112, -math.cos(math.pi * (i + 1) / n) * 112
        p += f'<path d="M0 6 C{xa * 1.02:.0f} 8 {xa * 1.1:.0f} 150 {xa * .20:.0f} 262 L{xb * .20:.0f} 262 C{xb * 1.1:.0f} 150 {xb * 1.02:.0f} 8 0 6 Z" fill="{cols[i % 3]}"/>'
    band = "".join(f'<path d="M{x} 128 l12 -14 12 14 -12 14 Z" fill="#138086"/><circle cx="{x + 12}" cy="128" r="4" fill="#ffe49a"/>' for x in range(-84, 80, 24))
    return f'<g transform="translate(128 6)">{p}<path d="M-94 110 Q0 134 94 110 L88 148 Q0 170 -88 148 Z" fill="#fff6ea" opacity=".9"/>{band}<path d="M0 6 C-114 8 -123 150 -22 262 L22 262 C123 150 114 8 0 6 Z" fill="url(#ball)" stroke="#b97a22" stroke-width="3"/><path d="M-20 264 L-16 304 M20 264 L16 304" stroke="{INK}" stroke-width="3"/><path d="M-24 302 h48 l-6 38 h-36 z" fill="#b9773a" stroke="{INK}" stroke-width="3"/><path d="M-22 314 h44" stroke="{GOLD}" stroke-width="5"/></g>'


def train():
    """a modern white express with a gold and blue stripe"""
    s = ""
    for i in range(4):
        x = 4 + i * 128
        s += f'<rect x="{x}" y="8" width="122" height="58" rx="9" fill="#fff" stroke="{INK}" stroke-width="3"/><rect x="{x + 9}" y="18" width="104" height="19" rx="5" fill="#33466e"/>' + "".join(f'<rect x="{x + 13 + j * 25}" y="20" width="20" height="15" rx="3" fill="#ffe7a0"/>' for j in range(4)) + f'<path d="M{x + 2} 45 h118" stroke="#f3c65f" stroke-width="6"/><path d="M{x + 2} 53 h118" stroke="#2f6fd0" stroke-width="6"/><circle cx="{x + 26}" cy="70" r="8" fill="{INK}"/><circle cx="{x + 96}" cy="70" r="8" fill="{INK}"/>'
    return s + f'<path d="M516 66 V17 Q516 8 526 8 H584 Q630 14 648 52 Q650 66 640 66 Z" fill="#fff" stroke="{INK}" stroke-width="3"/><path d="M590 16 Q618 22 632 38 H590 Z" fill="#33466e"/><rect x="526" y="18" width="54" height="19" rx="5" fill="#33466e"/><rect x="530" y="20" width="20" height="15" rx="3" fill="#ffe7a0"/><rect x="555" y="20" width="20" height="15" rx="3" fill="#ffe7a0"/><path d="M518 45 H638" stroke="#f3c65f" stroke-width="6"/><path d="M518 53 H645" stroke="#2f6fd0" stroke-width="6"/><circle cx="546" cy="70" r="8" fill="{INK}"/><circle cx="612" cy="70" r="8" fill="{INK}"/><circle cx="640" cy="55" r="5" fill="#fff3b0"/>'


def bits():
    """1024 x 512; the places of the cells are in Shaders.POINT_VS and Scene"""
    petals = "".join(f'<path d="M0 0 C-27 -14 -28 -52 0 -56 C28 -52 27 -14 0 0 Z" transform="rotate({k * 72})"/>' for k in range(5))
    pf = "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in ((0, 0, 34), (-28, 10, 24), (28, 10, 24), (-12, -20, 22), (16, -18, 20)))
    gond = "".join(f'<g transform="translate({760 + k * 88} 258)"><path d="M0 0 V26" stroke="{INK}" stroke-width="4"/><rect x="-30" y="24" width="60" height="62" rx="16" fill="{c}" stroke="{INK}" stroke-width="3"/><rect x="-22" y="34" width="44" height="26" rx="7" fill="#dff6ff"/><circle cx="-8" cy="50" r="8" fill="#ffe3cc"/><circle cx="10" cy="51" r="7" fill="#ffe3cc"/><path d="M-16 47 q8 -11 16 0 Z M3 49 q7 -10 14 0 Z" fill="#4e3b40"/><path d="M-28 70 h56" stroke="{GOLD}" stroke-width="6"/></g>' for k, c in enumerate(("#ff6f7d", "#46c2b8", "#ffb14a")))
    cabs = "".join(f'<g transform="translate({30 + k * 52} 420)"><path d="M0 -8 V6" stroke="#fff" stroke-width="4"/><path d="M-20 24 Q-20 4 0 4 Q20 4 20 24 Z" fill="{c}"/><rect x="-20" y="24" width="40" height="8" fill="#dff6ff"/><path d="M-20 32 H20 Q18 50 0 50 Q-18 50 -20 32 Z" fill="{c}"/><path d="M-20 32 H20" stroke="#fff" stroke-width="3"/></g>' for k, c in enumerate(CAB))
    wing = f'<g transform="translate(590 310)"><path d="M0 4 C-20 -52 -62 -44 -52 -10 C-46 10 -20 8 0 6 C20 8 46 10 52 -10 C62 -44 20 -52 0 4 Z" fill="#ff9a3c"/><path d="M0 8 C-16 10 -40 20 -30 38 C-20 48 -6 30 0 10 C6 30 20 48 30 38 C40 20 16 10 0 8 Z" fill="#ffd045"/><circle cx="-34" cy="-18" r="7" fill="#fff"/><circle cx="34" cy="-18" r="7" fill="#fff"/><path d="M0 -14 V26" stroke="{INK}" stroke-width="7" stroke-linecap="round"/><path d="M-2 -16 q-6 -16 -14 -18 M2 -16 q6 -16 14 -18" stroke="{INK}" stroke-width="3" fill="none"/></g>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 512" width="1024" height="512"><defs>{people_defs()}
    <radialGradient id="d"><stop offset="0" stop-color="#fff"/><stop offset=".35" stop-color="#fff" stop-opacity=".62"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient></defs>
    {balloon()}<g transform="translate(270 4)">{train()}</g>
    <g transform="translate(330 170)"><path d="M0 44 C-70 -4 -44 -52 -16 -46 Q-4 -44 0 -28 Q4 -44 16 -46 C44 -52 70 -4 0 44 Z" fill="#ff5d7a" stroke="#fff" stroke-width="7"/><path d="M-30 -18 q4 -14 16 -14" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity=".85"/></g>
    <g transform="translate(460 170)"><g fill="#ff5d86" stroke="#fff" stroke-width="3">{petals}</g><circle r="10" fill="#c2185b"/><path d="M0 0 L20 -28" stroke="#ffd045" stroke-width="8" stroke-linecap="round"/></g>
    <g transform="translate(590 170)"><path d="M0 -58 Q5 -5 58 0 Q5 5 0 58 Q-5 5 -58 0 Q-5 -5 0 -58 Z" fill="#fff"/></g>
    <circle cx="720" cy="170" r="60" fill="url(#d)"/><g transform="translate(850 175)" fill="#fff" filter="url(#b6)">{pf}</g>
    <g transform="translate(330 310)"><path d="M-16 34 V-40 L34 -50 V22" fill="none" stroke="#fff" stroke-width="17" stroke-linejoin="round"/><ellipse cx="-28" cy="34" rx="22" ry="17" fill="#fff"/><ellipse cx="22" cy="22" rx="22" ry="17" fill="#fff"/><path d="M-16 34 V-40 L34 -50 V22" fill="none" stroke="#ffb02e" stroke-width="9" stroke-linejoin="round"/><ellipse cx="-28" cy="34" rx="16" ry="11" fill="#ffb02e"/><ellipse cx="22" cy="22" rx="16" ry="11" fill="#ffb02e"/></g>
    <g transform="translate(460 310)"><path d="M0 48 C-36 24 -34 -34 0 -50 C34 -34 36 24 0 48 Z" fill="#ff9ab5"/><path d="M0 40 C-6 10 -4 -20 0 -40" stroke="#fff" stroke-width="5" fill="none" opacity=".7"/></g>
    {wing}{gond}{cabs}</svg>''', 1024, 512


# ---- friends who live there: 300 x 320 each, they come up from behind the flowers ---------------------------------------------

def kawaii(y=0, d=34, big=1.0, mouth="smile"):
    e = "".join(f'<ellipse cx="{s * d}" cy="{y}" rx="{11 * big}" ry="{14 * big}" fill="#2b1420"/><circle cx="{s * d - 4}" cy="{y - 5}" r="{4.6 * big}" fill="#fff"/><circle cx="{s * d + 4}" cy="{y + 5}" r="2.4" fill="#fff"/><ellipse cx="{s * (d + 20)}" cy="{y + 19}" rx="13" ry="8" fill="#ff7f8e" opacity=".6"/>' for s in (-1, 1))
    m = '<path d="M-15 {0} Q0 {1} 15 {0} Q12 {2} 0 {2} Q-12 {2} -15 {0} Z" fill="#a82d47"/><path d="M-8 {3} q8 -7 16 0 q-3 6 -8 6 q-5 0 -8 -6 Z" fill="#ff8f9c"/>'.format(y + 17, y + 22, y + 38, y + 32)
    return e + m


def friend(p):
    leaf = "#2b1420"
    if p == 0:      # dolphin
        return f'<path d="M-78 300 C-116 180 -84 60 6 44 C86 34 112 110 96 182 C90 230 84 270 88 300 Z" fill="#4fb6de"/><path d="M-30 300 C-56 230 -40 178 8 166 C60 160 78 200 70 300 Z" fill="#eafaff"/><path d="M-70 120 Q-128 92 -132 34 Q-82 44 -52 84 Z" fill="#3a9cc8"/><path d="M-74 214 Q-140 200 -146 150 Q-96 154 -66 186 Z M90 206 Q142 176 138 124 Q100 140 84 176 Z" fill="#3a9cc8"/><path d="M-26 132 Q8 118 52 130 Q74 150 44 162 Q8 170 -22 160 Q-44 148 -26 132 Z" fill="#7fd0ec"/><g transform="translate(12 104)">{kawaii(0, 36)}</g><path d="M-34 60 Q-10 48 16 50" stroke="#fff" stroke-width="8" opacity=".5" fill="none" stroke-linecap="round"/>'
    if p == 1:      # cat
        return f'<path d="M-70 300 Q-84 210 0 200 Q84 210 70 300 Z" fill="#ffb35c"/><path d="M-34 300 Q-36 236 0 234 Q36 236 34 300 Z" fill="#fff4df"/><path d="M-88 116 L-84 20 L-30 54 H30 L84 20 L88 116 Z" fill="#ffb35c"/><path d="M-74 74 L-74 42 L-50 58 Z M74 74 L74 42 L50 58 Z" fill="#ff9ab5"/><ellipse cy="130" rx="98" ry="84" fill="#ffb35c"/><path d="M-14 50 v28 M8 48 v34 M30 54 v24 M-98 124 h26 M-94 144 h22 M98 124 h-26 M94 144 h-22" stroke="#e8853a" stroke-width="9" stroke-linecap="round"/><ellipse cy="160" rx="42" ry="28" fill="#fff4df"/><g transform="translate(0 126)">{kawaii(0, 42, 1.15)}</g><path d="M-7 138 h14 l-7 8 Z" fill="#ff6f8d"/><path d="M-56 150 l-44 -4 M-56 160 l-42 8 M56 150 l44 -4 M56 160 l42 8" stroke="{leaf}" stroke-width="3" opacity=".5"/><path d="M-60 214 Q0 236 60 214 L58 230 Q0 252 -58 230 Z" fill="#e63950"/><circle cy="240" r="12" fill="{GOLD}"/><path d="M70 250 Q118 232 104 190" stroke="#ffb35c" stroke-width="28" stroke-linecap="round" fill="none"/>'
    if p == 2:      # cup of white coffee
        return f'<path d="M92 130 Q150 126 146 180 Q140 230 80 226" fill="none" stroke="#fff" stroke-width="22"/><path d="M-100 96 H100 L84 262 Q0 292 -84 262 Z" fill="#fffaf0"/><path d="M-96 140 L-88 222 Q0 246 88 222 L96 140 Q0 164 -96 140 Z" fill="#e8504f"/><path d="M-96 140 Q0 164 96 140 M-88 222 Q0 246 88 222" stroke="{GOLD}" stroke-width="7" fill="none"/><ellipse cy="96" rx="100" ry="28" fill="#fff"/><ellipse cy="97" rx="86" ry="21" fill="#c98a55"/><path d="M0 110 C-30 96 -20 82 0 90 C20 82 30 96 0 110 Z" fill="#fff0dc"/><g transform="translate(0 184)">{kawaii(0, 38, 1.05)}</g><path d="M-34 66 q-20 -22 0 -42 q16 -18 2 -36 M10 60 q-20 -22 0 -42 q16 -18 2 -32 M48 66 q-18 -20 0 -38" stroke="#fff" stroke-width="11" fill="none" stroke-linecap="round" opacity=".85"/><ellipse cy="288" rx="120" ry="20" fill="#fff" stroke="{GOLD}" stroke-width="5"/>'
    if p == 3:      # strawberry
        seeds = "".join(f'<ellipse cx="{x}" cy="{y}" rx="5" ry="7" fill="#ffe08a"/>' for x, y in ((-70, 120), (-34, 104), (34, 104), (70, 120), (-82, 170), (82, 170), (-50, 218), (50, 218), (-18, 250), (18, 252), (0, 118)))
        return f'<path d="M0 296 C-140 230 -138 74 0 90 C138 74 140 230 0 296 Z" fill="#f2364f"/><path d="M-92 128 Q-86 100 -54 94" stroke="#fff" stroke-width="12" fill="none" stroke-linecap="round" opacity=".45"/>{seeds}<path d="M-96 84 L-44 46 L-8 78 L0 26 L14 78 L52 44 L96 86 L48 104 L0 92 L-46 104 Z" fill="#3aa56b" stroke="#2b8a56" stroke-width="4" stroke-linejoin="round"/><path d="M0 60 q-2 -34 20 -44" stroke="#2b8a56" stroke-width="12" fill="none" stroke-linecap="round"/><g transform="translate(0 168)">{kawaii(0, 38, 1.1)}</g><g transform="translate(66 62)"><circle r="13" fill="#ffd045"/>' + "".join(f'<circle cx="{20 * math.cos(k * 1.257):.0f}" cy="{20 * math.sin(k * 1.257):.0f}" r="11" fill="#fff"/>' for k in range(5)) + '<circle r="9" fill="#ffd045"/></g>'
    if p == 4:      # hornbill
        return f'<path d="M-76 300 Q-100 170 -20 140 Q80 140 86 300 Z" fill="#33284a"/><path d="M-34 300 Q-42 214 4 206 Q48 214 44 300 Z" fill="#fff"/><path d="M-72 210 Q-134 210 -140 274 Q-96 286 -66 260 Z M78 214 Q130 206 142 262 Q108 282 74 262 Z" fill="#4a3a6a"/><circle cx="0" cy="110" r="78" fill="#33284a"/><ellipse cx="4" cy="122" rx="56" ry="50" fill="#fff6ea"/><path d="M-58 62 Q-20 -14 70 18 Q92 30 86 52 Q40 30 6 62 Z" fill="#ff8a2e"/><path d="M-46 48 Q0 14 66 30" stroke="#ffd98a" stroke-width="8" fill="none" stroke-linecap="round"/><path d="M-14 126 Q20 104 104 146 Q120 166 100 176 Q40 166 -10 152 Z" fill="#ffc64d"/><path d="M-8 142 Q50 150 104 162" stroke="#d9853a" stroke-width="4" fill="none"/>' + "".join(f'<ellipse cx="{x}" cy="106" rx="12" ry="15" fill="#2b1420"/><circle cx="{x - 4}" cy="100" r="5" fill="#fff"/>' for x in (-26, 34)) + '<ellipse cx="-44" cy="130" rx="13" ry="8" fill="#ff7f8e" opacity=".6"/><path d="M-60 176 Q0 206 62 176 L60 196 Q0 226 -58 196 Z" fill="#8a6ad9"/>'
    if p == 5:      # monkey
        return f'<path d="M-66 300 Q-76 214 0 204 Q76 214 66 300 Z" fill="#a8785a"/><path d="M-32 300 Q-34 240 0 238 Q34 240 32 300 Z" fill="#ffe3cc"/><circle cx="-94" cy="122" r="34" fill="#a8785a"/><circle cx="94" cy="122" r="34" fill="#a8785a"/><circle cx="-94" cy="122" r="20" fill="#ffc9a8"/><circle cx="94" cy="122" r="20" fill="#ffc9a8"/><ellipse cy="122" rx="92" ry="86" fill="#a8785a"/><path d="M0 74 C-24 50 -74 66 -70 112 C-68 176 -34 190 0 190 C34 190 68 176 70 112 C74 66 24 50 0 74 Z" fill="#ffe3cc"/><path d="M-10 38 Q-2 12 20 14 Q10 26 16 40 Z" fill="#a8785a"/><g transform="translate(0 124)">{kawaii(0, 34, 1.1)}</g><path d="M-6 136 q3 4 5 0 M2 136 q3 4 5 0" stroke="#a8785a" stroke-width="3" fill="none"/><path d="M58 236 Q112 226 108 170" stroke="#a8785a" stroke-width="26" stroke-linecap="round" fill="none"/><path d="M96 176 Q70 120 104 82 Q114 78 116 90 Q104 130 130 166 Z" fill="#ffd94a" stroke="#d9992f" stroke-width="3"/><path d="M102 82 l2 -14 11 2 0 14 Z" fill="#7a4b34"/>'
    # tiger
    return f'<path d="M-74 300 Q-86 212 0 202 Q86 212 74 300 Z" fill="#ff9a3c"/><path d="M-34 300 Q-36 238 0 236 Q36 238 34 300 Z" fill="#fff6ea"/><circle cx="-72" cy="54" r="32" fill="#ff9a3c"/><circle cx="72" cy="54" r="32" fill="#ff9a3c"/><circle cx="-72" cy="56" r="17" fill="#fff6ea"/><circle cx="72" cy="56" r="17" fill="#fff6ea"/><ellipse cy="126" rx="102" ry="88" fill="#ff9a3c"/><path d="M0 40 v34 M-24 42 l6 28 M24 42 l-6 28 M-102 110 l30 6 M-102 138 l28 -2 M102 110 l-30 6 M102 138 l-28 -2 M-70 238 l22 6 M70 238 l-22 6 M-74 264 l22 2 M74 264 l-22 2" stroke="{leaf}" stroke-width="9" stroke-linecap="round"/><ellipse cx="-24" cy="158" rx="32" ry="26" fill="#fff6ea"/><ellipse cx="24" cy="158" rx="32" ry="26" fill="#fff6ea"/><g transform="translate(0 122)">{kawaii(0, 44, 1.15)}</g><path d="M-10 134 h20 l-10 11 Z" fill="#ff6f8d"/><path d="M-64 58 Q-60 0 0 -4 Q60 0 64 58 Q0 26 -64 58 Z" fill="#1a1428"/><path d="M-64 58 Q0 26 64 58 L63 44 Q0 12 -62 44 Z" fill="{GOLD}"/>' + people.flag(92, 236, .62, 150) + '<path d="M66 262 Q104 262 102 232" stroke="#ff9a3c" stroke-width="28" stroke-linecap="round" fill="none"/>'


def friends():
    s = "".join(f'<svg x="{k * 300}" y="0" width="300" height="320" viewBox="-150 0 300 320"><g transform="translate(0 18)">{friend(k)}</g></svg>' for k in range(7))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2100 320" width="2100" height="320"><defs>{people_defs()}</defs>{s}</svg>', 2100, 320


# ---- name plates: 760 x 210 each --------------------------------------------------------------------------------------------------

def signs():
    s = ""
    for p in range(7):
        dots = ""
        for k in range(7):
            x = 380 + (k - 3) * 52
            if k < 6:
                dots += f'<path d="M{x + 10} 176 h32" stroke="{"#f3c65f" if k < p else "#8a7a9e"}" stroke-width="3" stroke-dasharray="5 5"/>'
            dots += f'<circle cx="{x}" cy="176" r="{9 if k == p else 5.5}" fill="{GOLD if k <= p else "#8a7a9e"}"/>' + (f'<circle cx="{x}" cy="176" r="14" fill="none" stroke="#ffe49a" stroke-width="2.5"/>' if k == p else "")
        size = 66 if len(THAI[p]) < 11 else 54
        corner = "".join(f'<g transform="translate({x} {y}) scale({sx} {sy})"><path d="M0 26 Q0 0 26 0 M8 34 Q8 8 34 8" fill="none" stroke="url(#gold)" stroke-width="3"/><circle cx="18" cy="18" r="4" fill="#ffe49a"/></g>' for x, y, sx, sy in ((34, 22, 1, 1), (726, 22, -1, 1), (34, 188, 1, -1), (726, 188, -1, -1)))
        s += f'''<g transform="translate(0 {p * 210})"><rect x="14" y="8" width="732" height="194" rx="44" fill="#2b1b45" fill-opacity=".90"/><rect x="16" y="10" width="728" height="190" rx="42" fill="none" stroke="url(#gold)" stroke-width="5"/><rect x="26" y="20" width="708" height="170" rx="34" fill="none" stroke="#f3c65f" stroke-width="1.5" opacity=".7"/>{corner}
        <text x="380" y="{86 if size == 66 else 82}" font-family="Leelawadee UI, Noto Sans Thai, sans-serif" font-weight="700" font-size="{size}" text-anchor="middle" fill="url(#goldv)">{THAI[p]}</text>
        <text x="380" y="134" font-family="Georgia, serif" font-size="29" letter-spacing="2" text-anchor="middle" fill="#fff3dc">{NAMES[p]}<tspan font-family="Leelawadee UI, sans-serif" font-size="25" letter-spacing="0" fill="#ffd3a8">  •  {NOTE[p]}</tspan></text>{dots}</g>'''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 1470" width="760" height="1470"><defs>{people_defs()}</defs>{s}</svg>', 760, 1470


ALL = {"car": car, "car_empty": lambda: car(False), "wheel": wheel, "ferris": ferris, "bits": bits, "friends": friends, "signs": signs}
