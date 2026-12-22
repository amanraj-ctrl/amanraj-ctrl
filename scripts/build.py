#!/usr/bin/env python3
"""Draw every SVG and write README.md from config/profile.json and data/. Standard library only.

One coral thread starts as the laptop's cable and runs through the whole page. Panels are stacked with no gap;
SEAMS says where the thread crosses from one panel to the next, so it never breaks.
Colours are CSS variables. Every panel is written once per theme, because Safari ignores the theme inside an SVG image.
"""
import base64, datetime, hashlib, json, math, pathlib, random, struct, zlib
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/profile.json").read_text())
DATA = json.loads((ROOT / "data/github.json").read_text())
FONTS = ROOT / "scripts/fonts"
WIDTHS = json.loads((FONTS / "widths.json").read_text())
ICONS = json.loads((ROOT / "scripts/icons.json").read_text())
INK, MUTED, LINE, ACCENT, SURFACE, SURFACE2, BG, MINT, THREAD2 = (f"var(--{k})" for k in ("ink", "muted", "line", "accent", "surface", "surface2", "bg", "mint", "thread2"))
FAMILY = {"display": "'D','Helvetica Neue',Arial,sans-serif", "body": "'B','Helvetica Neue',Arial,sans-serif", "mono": "'M',ui-monospace,Menlo,Consolas,monospace"}
TRACK = {"display": -.042, "body": -.008, "mono": 0}


# ---------------------------------------------------------------- text
def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


FACES = "".join(f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{b64(FONTS / (k + '.woff2'))}) format('woff2')}}"
                for n, k in (("D", "display"), ("B", "body"), ("M", "mono")))


def tw(s, font, size):
    return (sum(WIDTHS[font].get(c, .6) for c in s) + TRACK[font] * len(s)) * size


def fit(s, font, size, width):
    return min(size, size * width / tw(s, font, size))


def wrap(s, font, size, width):
    lines, cur = [], ""
    for word in s.split():
        if cur and tw(cur + " " + word, font, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return lines + [cur]


def text(x, y, s, font="body", size=15, fill=INK, anchor="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAMILY[font]}" font-size="{size:.4g}" fill="{fill}"'
            + (f' text-anchor="{anchor}"' if anchor != "start" else "") + (f' letter-spacing="{TRACK[font] * size:.2f}"' if TRACK[font] else "") + f' {extra}>{escape(s)}</text>')


def para(x, y, s, width, font="body", size=15, fill=INK, lead=1.45, anchor="start"):
    out = ""
    for line in wrap(s, font, size, width):
        out += text(x, y, line, font, size, fill, anchor)
        y += size * lead
    return out, y


def icon(name, x, y, size, fill):
    if name not in ICONS:
        return text(x + size / 2, y + size * .7, name, "mono", size * .5, fill, "middle")
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" d="{ICONS[name]}" fill="{fill}"/>'


# ---------------------------------------------------------------- panel frame
THEMES = {"": "--bg:#070708;--ink:#F4F4F5;--muted:#A4A4AD;--line:#2B2B30;--accent:#FF6B5E;--thread2:#FFB3A8;--surface:#101013;--surface2:#19191D;--mint:#6EE7B7;--bead:#FFFFFF;--glow:.9;--shade:.5;--cast:0",
          "-light": "--bg:#F6F4EF;--ink:#101012;--muted:#4D4D56;--line:#D3CFC5;--accent:#D63A28;--thread2:#F08A7C;--surface:#FFFFFF;--surface2:#ECE9E1;--mint:#0E8F63;--bead:#5E1108;--glow:.28;--shade:.18;--cast:.13"}
CSS = """
@keyframes flow{to{stroke-dashoffset:-1000}}
@keyframes sway{0%,100%{transform:rotate(calc(var(--a)*-1))}50%{transform:rotate(var(--a))}}
@keyframes float{0%,100%{transform:translateY(-4px)}50%{transform:translateY(5px)}}
@keyframes blink{50%{opacity:0}}
@keyframes breathe{0%,100%{opacity:.35}50%{opacity:1}}
@keyframes spin{to{transform:rotate(360deg)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""
W_, M_ = 880, 400
# where the thread leaves the bottom of each panel (desktop, phone)
SEAMS = {"hero": (822, 372), "identity": (28, 11), "year": (822, 376), "receipt": (28, 11), "keyboard": (822, 376), "projects": (440, 200)}


class Panel:
    def __init__(self, name, h, mobile, alt, came, theme):
        self.theme = theme
        self.name, self.h, self.m, self.alt, self.came = name, h, mobile, alt, came
        self.w = M_ if mobile else W_
        self.x = 24 if mobile else 56
        self.r = self.w - self.x
        self.cw = self.r - self.x
        self.out = SEAMS.get(name, (440, 200))[mobile]
        self.rnd = random.Random(name)
        self.defs, self.css, self.body, self.n = "", "", "", 0

    def add(self, *parts):
        self.body += "".join(parts)

    def thread(self, d, width=2.4, speed=7, pulse=True, cls=""):
        """The coral thread: soft shadow, strand, twist, and a bead of light travelling along it."""
        common = f'd="{d}" fill="none" stroke-linecap="round" stroke-linejoin="round"'
        return (f'<g{cls}><path {common} stroke="#000" stroke-opacity="var(--cast)" stroke-width="{width + .6}" transform="translate(2 4)"/>'
                f'<path {common} stroke="{ACCENT}" stroke-width="{width}"/><path {common} stroke="{THREAD2}" stroke-width="{width * .42:.2f}" stroke-dasharray="3.2 4.2"/>'
                + (f'<path {common} stroke="var(--bead)" stroke-width="{width * 1.25:.2f}" pathLength="1000" stroke-dasharray="26 974" style="animation:flow {speed}s linear infinite"/>' if pulse else "") + "</g>")

    def tag(self, x, top, length, label, angle=2.5, size=12, prefix="", dur=5.0, tilt=0):
        """A paper tag hanging on a string, swinging from its top end."""
        full = tw(prefix + label, "mono", size)
        w, h, y = full + size * 1.9, size * 2.35, top + length
        delay = -self.rnd.uniform(0, 6)
        return (f'<g style="--a:{angle}deg;transform-origin:{x:.0f}px {top}px;animation:sway {dur:.1f}s ease-in-out {delay:.1f}s infinite">'
                f'<path d="M{x:.0f} {top}V{y + 7:.0f}" stroke="{MUTED}" stroke-opacity=".75"/>'
                f'<g transform="rotate({tilt} {x:.0f} {y:.0f})"><rect x="{x - w / 2 + 3:.1f}" y="{y + 5:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="#000" opacity="var(--cast)"/>'
                f'<rect x="{x - w / 2:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="3" fill="{SURFACE2}" stroke="{MUTED}" stroke-opacity=".55"/>'
                f'<circle cx="{x:.1f}" cy="{y + 5:.1f}" r="2" fill="{BG}" stroke="{MUTED}" stroke-width=".8"/>'
                + (text(x - full / 2, y + h * .72, prefix, "mono", size, ACCENT) if prefix else "")
                + text(x - full / 2 + tw(prefix, "mono", size), y + h * .72, label, "mono", size) + "</g></g>")

    def typer(self, x, y, phrases, font, size, fill, caret=MINT, hold=4.2, start=0.0):
        """Types each phrase, holds it, clears it, forever. With motion off the first phrase simply stays."""
        n, out = len(phrases), ""
        for i, s in enumerate(phrases):
            k = self.n = self.n + 1
            wid, a, b = tw(s, font, size), 100 * i / n, 100 * (i + 1) / n
            on, chars = 100 / n, len(s)
            hide = "" if i == 0 else f"0%,{a:.2f}%{{transform:scaleX(0)}}"
            hold0 = "" if i == 0 else f"0%,{a:.2f}%{{opacity:0;transform:translateX(0)}}"
            self.css += (f"@keyframes t{k}{{{hide}{a + .01:.2f}%{{transform:scaleX(0);animation-timing-function:steps({chars})}}{a + on * .3:.2f}%{{transform:scaleX(1)}}{b - on * .13:.2f}%{{transform:scaleX(1);animation-timing-function:steps({chars})}}{b - .02:.2f}%,100%{{transform:scaleX(0)}}}}"
                         f"@keyframes k{k}{{{hold0}{a + .01:.2f}%{{opacity:1;transform:translateX(0);animation-timing-function:steps({chars})}}{a + on * .3:.2f}%{{opacity:1;transform:translateX({wid:.1f}px)}}{b - on * .13:.2f}%{{opacity:1;transform:translateX({wid:.1f}px);animation-timing-function:steps({chars})}}"
                         f"{b - .02:.2f}%{{opacity:1;transform:translateX(0)}}{min(b, 99.99):.2f}%,100%{{opacity:0;transform:translateX(0)}}}}")
            rest = "" if i == 0 else "transform:scaleX(0);"
            self.defs += (f'<clipPath id="t{k}"><rect x="{x:.1f}" y="{y - size * 1.1:.1f}" width="{wid + size * .1:.1f}" height="{size * 1.5:.1f}" '
                          f'style="transform-origin:{x:.1f}px 0;{rest}animation:t{k} {n * hold}s linear {start}s infinite"/></clipPath>')
            out += (f'<g clip-path="url(#t{k})">{text(x, y, s, font, size, fill)}</g>'
                    f'<rect x="{x + size * .06:.1f}" y="{y - size * .82:.1f}" width="{max(2, size * .07):.1f}" height="{size:.1f}" fill="{caret}" opacity="0" style="animation:k{k} {n * hold}s linear {start}s infinite"/>')
        return out

    def heading(self, y, title, sub=None):
        size = 30 if self.m else 46
        size = fit(title, "display", size, self.cw)
        self.add(text(self.x, y, title, "display", size))
        if sub:
            t, y = para(self.x, y + (26 if self.m else 32), sub, self.cw * (1 if self.m else .62), size=14.5 if self.m else 17, fill=MUTED)
            self.add(t)
        return y

    def svg(self):
        body = f'<rect width="{self.w}" height="{self.h}" fill="{BG}"/>' + self.body
        clip = {"hero": f"M0 {self.h}V16Q0 0 16 0H{self.w - 16}Q{self.w} 0 {self.w} 16V{self.h}Z",
                "base": f"M0 0H{self.w}V{self.h - 16}Q{self.w} {self.h} {self.w - 16} {self.h}H16Q0 {self.h} 0 {self.h - 16}Z"}.get(self.name)
        defs = self.defs
        if clip:
            defs += f'<clipPath id="round"><path d="{clip}"/></clipPath>'
            body = f'<g clip-path="url(#round)">{body}</g>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" preserveAspectRatio="none" role="img" '
                f'aria-labelledby="t"><title id="t">{escape(self.alt)}</title><style>:root{{{THEMES[self.theme]}}}{FACES}{CSS}{self.css}</style><defs>{defs}</defs>{body}</svg>\n')


# ---------------------------------------------------------------- avatar
def portrait_path():
    return ROOT / (CFG["portrait"] or "data/avatar.img")


def crest_cells():
    """GitHub's default avatar is a 5x5 pattern unique to the account. Return its filled cells, or None for a real photo."""
    raw = portrait_path().read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n" or len(raw) > 6000:
        return None
    pos, idat = 8, b""
    while pos < len(raw):
        n, kind = struct.unpack(">I4s", raw[pos:pos + 8])
        chunk = raw[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", chunk)
        idat += chunk if kind == b"IDAT" else b""
        pos += 12 + n
    if (w, h, depth, ctype, inter) != (420, 420, 8, 2, 0):
        return None
    data, bpp, stride = zlib.decompress(idat), 3, w * 3
    prev, rows = bytearray(stride), []
    for y in range(h):
        f, line = data[y * (stride + 1)], bytearray(data[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride):
            a, b, c = (line[i - bpp] if i >= bpp else 0), prev[i], (prev[i - bpp] if i >= bpp else 0)
            if f == 1: line[i] = (line[i] + a) & 255
            elif f == 2: line[i] = (line[i] + b) & 255
            elif f == 3: line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c
                line[i] = (line[i] + min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]) & 255
        prev = line
        rows.append(line)
    back = rows[2][6:9]
    return [(cx, cy) for cy in range(5) for cx in range(5) if rows[70 + cy * 70][(70 + cx * 70) * 3:][:3] != back]


CELLS = crest_cells()
# The account's original pattern stays on as the small logo after a photo replaces it.
MARK = CELLS or [(x, y) for y, row in enumerate(CFG["mark"]) for x, c in enumerate(row) if c == "#"]


def crest(x, y, size, fill):
    s = size / 5
    return "".join(f'<rect x="{x + cx * s:.2f}" y="{y + cy * s:.2f}" width="{s * .9:.2f}" height="{s * .9:.2f}" fill="{fill}"/>' for cx, cy in MARK)


# ---------------------------------------------------------------- the laptop, in real 3D
RX, RY, LW, LD, LH, LT = math.radians(-14), math.radians(-24), 560, 350, 360, 13


def project3(x, y, z):
    x1, z1 = x * math.cos(RY) + z * math.sin(RY), -x * math.sin(RY) + z * math.cos(RY)
    return x1, y * math.cos(RX) - z1 * math.sin(RX)


def plane(origin, u, v):
    """CSS matrix that lays flat artwork on a plane. Parallel projection keeps every plane an exact 2D matrix."""
    o = project3(*origin)
    a, b = (tuple(q - r for q, r in zip(project3(*(i + j for i, j in zip(origin, d))), o)) for d in (u, v))
    return f"matrix({a[0]:.4f},{a[1]:.4f},{b[0]:.4f},{b[1]:.4f},{o[0]:.2f},{o[1]:.2f})"


def lid_plane(deg):
    a = math.radians(deg)
    # artwork is drawn from the top edge down, the hinge is the bottom edge
    top = (-LW / 2, -LH * math.cos(a), -LH * math.sin(a) - LD / 2)
    return plane(top, (1, 0, 0), (0, math.cos(a), math.sin(a)))


def laptop(p, cx, cy, k, screen, intro=True):
    """screen(p) returns flat artwork for a 534 x 334 display."""
    steps, t0, t1 = 22, 9, 36   # the lid opens between 9% and 36% of the intro
    frames, flip = [], 0
    for i in range(steps + 1):
        u = i / steps
        deg = -89.5 + 93.5 * (1 - (1 - u) ** 3)
        pct = t0 + (t1 - t0) * u
        frames.append(f"{pct:.2f}%{{transform:{lid_plane(deg)}}}")
        if deg < -74.7:
            flip = pct
    n = p.n = p.n + 1
    if intro:
        p.css += (f"@keyframes lid{{0%{{transform:{lid_plane(-89.5)}}}{''.join(frames)}100%{{transform:{lid_plane(4)}}}}}"
                  f"@keyframes shut{{0%,{flip:.2f}%{{opacity:1}}{flip + .01:.2f}%,100%{{opacity:0}}}}@keyframes open{{0%,{flip:.2f}%{{opacity:0}}{flip + .01:.2f}%,100%{{opacity:1}}}}"
                  "@keyframes wake{0%,33%{opacity:1}35%{opacity:.55}36%{opacity:.9}41%,100%{opacity:0}}")
    lid = f"transform:{lid_plane(4)}" + (";animation:lid 3.6s linear backwards" if intro else "")
    an = lambda name: f' style="animation:{name} 3.6s linear backwards"' if intro else ""
    pts = lambda *q: " ".join(f"{a:.1f},{b:.1f}" for a, b in (project3(*c) for c in q))
    keys, y = "", 28
    lit = p.rnd.sample(range(58), 12)
    idx = 0
    for r, cnt in enumerate((13, 13, 13, 12, 9)):
        ws = [150 if r == 4 and i == 4 else 30 for i in range(cnt)]
        x = LW / 2 - (sum(ws) + 5 * (cnt - 1)) / 2
        for kw in ws:
            keys += f'<rect x="{x:.0f}" y="{y}" width="{kw}" height="22" rx="4" fill="#1D1E23"/>'
            if idx in lit:
                keys += f'<rect x="{x:.0f}" y="{y}" width="{kw}" height="22" rx="4" fill="#6EE7B7" opacity="0" style="animation:press {p.rnd.uniform(2.2, 4.6):.1f}s linear {5 if intro else 0 + p.rnd.uniform(0, 3):.1f}s infinite"/>'
            x += kw + 5
            idx += 1
        y += 27
    p.css += "@keyframes press{0%,90%,100%{opacity:0}92%,96%{opacity:.95}}"
    p.defs += (f'<linearGradient id="deck{n}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#4A4C54"/><stop offset=".6" stop-color="#303137"/><stop offset="1" stop-color="#26272B"/></linearGradient>'
               f'<linearGradient id="back{n}" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#5A5C65"/><stop offset="1" stop-color="#2C2D32"/></linearGradient>'
               f'<linearGradient id="gloss{n}" x1="0" y1="0" x2="1" y2=".7"><stop stop-color="#fff" stop-opacity=".12"/><stop offset=".36" stop-color="#fff" stop-opacity="0"/></linearGradient>'
               f'<radialGradient id="cast{n}"><stop stop-color="#000" stop-opacity=".75"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient><clipPath id="scr{n}"><rect width="534" height="334" rx="6"/></clipPath>')
    h, d = LW / 2, LD / 2
    return (f'<g transform="translate({cx} {cy}) scale({k})"><ellipse cx="-10" cy="58" rx="390" ry="125" fill="url(#cast{n})" opacity="var(--shade)"/>'
            f'<polygon points="{pts((-h, 0, d), (h, 0, d), (h, LT, d), (-h, LT, d))}" fill="#2A2B30"/><polygon points="{pts((h, 0, d), (h, 0, -d), (h, LT, -d), (h, LT, d))}" fill="#1B1C1F"/>'
            f'<g style="transform:{plane((-h, 0, -d), (1, 0, 0), (0, 0, 1))}"><rect width="{LW}" height="{LD}" rx="14" fill="url(#deck{n})"/><rect x="38" y="20" width="{LW - 76}" height="146" rx="6" fill="#0A0A0C"/>{keys}'
            f'<rect x="180" y="206" width="200" height="112" rx="8" fill="#3A3C43" stroke="#1C1D20"/>'
            f'<path d="M16 26v140M22 26v140M28 26v140M{LW - 16} 26v140M{LW - 22} 26v140M{LW - 28} 26v140" stroke="#0B0B0D" stroke-width="2" stroke-dasharray="2 3" opacity=".6"/></g>'
            f'<g style="{lid}"><g{an("open")}><rect x="-3" y="-3" width="{LW + 6}" height="{LH + 5}" rx="18" fill="#9C9EA6"/><rect width="{LW}" height="{LH}" rx="16" fill="#0A0A0C"/>'
            f'<g transform="translate(13 13)" clip-path="url(#scr{n})"><rect width="534" height="334" fill="#0C0F16"/>{screen(p)}<rect width="534" height="334" fill="url(#gloss{n})"/>'
            + (f'<rect width="534" height="334" fill="#050507" opacity="0"{an("wake")}/>' if intro else "") + '</g></g>'
            + (f'<g opacity="0"{an("shut")}><rect width="{LW}" height="{LH}" rx="16" fill="url(#back{n})"/><circle cx="{LW / 2}" cy="{LH / 2}" r="26" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="3"/></g>' if intro else "")
            + "</g></g>")


# ---------------------------------------------------------------- hero
def hero(p):
    m, w, h = p.m, p.w, p.h
    rail = 58
    cx, cy, k = (w / 2 + 2, 402, .54) if m else (w / 2 + 6, 556, .76)
    p.css += """
@keyframes lamp{0%,33%{opacity:0}35%{opacity:.5}36%{opacity:.15}44%,100%{opacity:1}}
@keyframes hush{0%,33%{opacity:.16}35%{opacity:.6}36%{opacity:.25}44%,100%{opacity:1}}
@keyframes roam{0%,100%{transform:translate(0,0)}30%{transform:translate(38%,-9%)}60%{transform:translate(62%,12%)}80%{transform:translate(20%,16%)}}
"""
    # quiet field of characters, visible only where a slow light passes
    glyphs, cell = " .-+=/*", 20
    rows = ""
    for j in range(rail // cell + 1, h // cell):
        s = "".join(glyphs[min(6, int(abs(math.sin(i * .9 + j * .6) * math.sin(i * .21 - j * .37)) * 7.4))] for i in range(w // cell))
        rows += f'<text xml:space="preserve" x="6" y="{j * cell}">{escape(s)}</text>'
    p.defs += (f'<radialGradient id="spot"><stop stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient><mask id="roam"><circle cx="{w * .18:.0f}" cy="{h * .5:.0f}" r="{w * .3:.0f}" fill="url(#spot)" style="animation:roam 26s ease-in-out infinite"/></mask>'
               f'<radialGradient id="lamp"><stop stop-color="#B9D4FF" stop-opacity=".5"/><stop offset=".4" stop-color="#7FA0E8" stop-opacity=".2"/><stop offset="1" stop-color="#7FA0E8" stop-opacity="0"/></radialGradient>')
    p.add(f'<g mask="url(#roam)"><g font-family="{FAMILY["mono"]}" font-size="14" letter-spacing="{cell - 8.4:.1f}" fill="{MUTED}" opacity=".55">{rows}</g></g>')
    # the name, lit by the screen as the lid comes up
    lines, size = (["Aman Raj"], 224)
    size = fit(max(lines, key=len), "display", size, p.cw + (8 if m else 12))
    p.defs += (f'<linearGradient id="nm" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{INK}"/><stop offset=".62" stop-color="{INK}"/><stop offset="1" stop-color="{MUTED}"/></linearGradient>')
    y = rail + size * (.92 if m else .98)
    p.add(f'<g style="animation:hush 3.6s linear backwards">' + "".join(text(w / 2, y + i * size * .8, l, "display", size, "url(#nm)", "middle") for i, l in enumerate(lines)) + "</g>")
    p.add(f'<g style="animation:lamp 3.6s linear backwards"><ellipse cx="{cx + 20}" cy="{cy - 130 * k:.0f}" rx="{w * .5:.0f}" ry="{250 * k / .76:.0f}" fill="url(#lamp)" opacity="var(--glow)"/></g>')
    # thread: the laptop's cable, plugged in at the right edge of the deck
    px, py = project3(LW / 2, 6, -LD * .1)
    px, py = cx + px * k, cy + py * k
    if m:
        d = f"M{px:.0f} {py:.0f}c34 -4 40 34 14 40s-34 -26 -6 -30S{p.out} {h - 130} {p.out} {h}"
    else:
        d = f"M{px:.0f} {py:.0f}c46 -8 78 34 46 52s-66 -22 -30 -40S{p.out} {h - 120} {p.out} {h}"
    p.add(p.thread(d, 2.6, 5))
    p.add(f'<rect x="{px - 3:.0f}" y="{py - 4:.0f}" width="12" height="8" rx="2" fill="{INK}"/>')

    def screen(q):
        return (f'<path d="M0 27H534" stroke="#fff" stroke-opacity=".12"/>' + "".join(f'<circle cx="{16 + 13 * i}" cy="14" r="3.6" fill="{c}"/>' for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")))
                + text(62, 18, "aman.ts", "mono", 11, "#8B8F9C") + text(30, 84, "// now typing", "mono", 13, "#6D7280") + text(30, 140, "I’m", "display", 47, "#fff")
                + q.typer(30, 192, CFG["roles"], "display", 47, "#fff", "#6EE7B7", start=1.4)
                + text(30, 244, "who ships fast.", "display", 47, "#80848F") + text(30, 300, CFG["signoff"], "mono", 13, "#6D7280"))
    p.add(laptop(p, cx, cy, k, screen))
    # header rail and hanging tags
    p.add(f'<path d="M{p.x} {rail}H{p.r}" stroke="{LINE}"/>', crest(p.x, 24, 18, ACCENT), text(p.x + 28, 38, CFG["username"], "mono", 12 if m else 13))
    now = CFG["status"]
    s = 12 if m else 13
    p.add(text(p.r, 38, now, "mono", s, INK, "end"), f'<circle cx="{p.r - tw(now, "mono", s) - 11:.0f}" cy="34" r="3.6" fill="{MINT}" style="animation:breathe 2.4s ease-in-out infinite"/>')
    spots = [(62, 184), (336, 178)] if m else [(92, 306), (74, 428), (156, 480), (752, 292), (764, 386), (812, 486)]
    for i, ((x, ln), label) in enumerate(zip(spots, CFG["tags"])):
        learn = label.startswith("learning ")
        p.add(p.tag(x, rail, ln - rail, label.replace("learning ", ""), p.rnd.uniform(1.2, 2.4), 10.5 if m else 12, "learning " if learn else "", p.rnd.uniform(4.5, 7), p.rnd.uniform(-4, 4)))
    # words
    y = h - (124 if m else 92)
    if m:
        t, y = para(p.x, y, CFG["tagline"], p.cw - 34, "display", 23, lead=1.15)
        p.add(t, text(p.x, y + 6, CFG["role"], "display", 18, ACCENT))
    else:
        p.add(text(p.x, y, CFG["tagline"], "display", 31), text(p.x, y + 34, CFG["role"], "display", 23, ACCENT))


# ---------------------------------------------------------------- identity
def identity(p):
    m, h = p.m, p.h
    cx, cy, R = (p.w / 2, 190, 118) if m else (214, 238, 142)
    p.css += """
@keyframes stitch{0%{opacity:0;transform:scale(.4)}100%{opacity:1;transform:none}}
@keyframes sheen{0%,72%,100%{opacity:1}84%{opacity:.5}}
@keyframes sew{0%,100%{transform:translate(0,0) rotate(0)}50%{transform:translate(7px,10px) rotate(5deg)}}
@keyframes read{0%,60%,100%{opacity:.62}12%,40%{opacity:1}}
"""
    p.defs += (f'<pattern id="weave" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M0 0H7M0 0V7" stroke="{LINE}" stroke-width=".8"/></pattern><clipPath id="hoop"><circle cx="{cx}" cy="{cy}" r="{R - 7}"/></clipPath>'
               f'<linearGradient id="wood" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#E9B98C"/><stop offset=".5" stop-color="#B87A4B"/><stop offset="1" stop-color="#7D4A2B"/></linearGradient>')
    s0 = p.came
    # thread comes in, runs once round the hoop, and leaves
    top = f"M{s0} 0C{s0} 60 {cx + R + 30:.0f} 40 {cx + R * .72:.0f} {cy - R * .72:.0f}" if m else f"M{s0} 0C{s0} {30 if m else 34} {s0 - 40} {30 if m else 36} {s0 - (90 if m else 130)} {30 if m else 36}S{cx + R + (10 if m else 60)} {40 if m else 40} {cx + R * .72:.0f} {cy - R * .72:.0f}"
    p.add(p.thread(top, 2.4, 5))
    face = ""
    if CELLS is None:
        src = portrait_path().read_bytes()
        kind = "png" if src[:4] == b"\x89PNG" else "webp" if src[8:12] == b"WEBP" else "jpeg"
        face = f'<image href="data:image/{kind};base64,{base64.b64encode(src).decode()}" x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" preserveAspectRatio="xMidYMid slice"/>'
    else:
        cell = R * 1.16 / 5
        q = cell / 4
        for i, (gx, gy) in enumerate(CELLS):
            x, y = cx - cell * 2.5 + gx * cell, cy - cell * 2.5 + gy * cell
            a = "".join(f"M{x + q * u + 1:.1f} {y + q * v + 1:.1f}l{q - 1.6:.1f} {q - 1.6:.1f}" for u in range(4) for v in range(4))
            b = "".join(f"M{x + q * (u + 1) - .8:.1f} {y + q * v + 1:.1f}l{1.6 - q:.1f} {q - 1.6:.1f}" for u in range(4) for v in range(4))
            face += (f'<g style="transform-box:fill-box;transform-origin:center;animation:stitch .5s ease-out {.5 + i * .12:.2f}s backwards"><g style="animation:sheen 6s ease-in-out {(gx + gy) * .22:.2f}s infinite">'
                     f'<path d="{a}" stroke="{ACCENT}" stroke-width="{q * .42:.1f}" stroke-linecap="round"/><path d="{b}" stroke="{THREAD2}" stroke-width="{q * .42:.1f}" stroke-linecap="round"/></g></g>')
    p.add(f'<g style="--a:.9deg;transform-origin:{cx}px {cy - R - 20}px;animation:sway 7s ease-in-out infinite"><circle cx="{cx + 5}" cy="{cy + 12}" r="{R + 4}" fill="#000" opacity="var(--cast)"/><circle cx="{cx}" cy="{cy}" r="{R}" fill="{SURFACE}"/>'
          f'<g clip-path="url(#hoop)"><rect x="{cx - R}" y="{cy - R}" width="{2 * R}" height="{2 * R}" fill="url(#weave)"/>{face}</g>'
          f'<circle cx="{cx}" cy="{cy}" r="{R - 17}" fill="none" stroke="{ACCENT}" stroke-width="2.6" stroke-linecap="round" pathLength="1000" stroke-dasharray="11 9" style="animation:flow 60s linear infinite"/>'
          f'<circle cx="{cx}" cy="{cy}" r="{R - 2}" fill="none" stroke="url(#wood)" stroke-width="10"/><circle cx="{cx}" cy="{cy}" r="{R - 2}" fill="none" stroke="#000" stroke-opacity=".28" stroke-width="1"/>'
          f'<rect x="{cx - 13}" y="{cy - R - 17}" width="26" height="13" rx="3" fill="#C9A44C"/><path d="M{cx - 20} {cy - R - 10.5}h40" stroke="#8A6D28" stroke-width="3" stroke-linecap="round"/>'
          + needle(cx + R * .30, cy + R * .52, 74 if m else 88, 38, "sew 4s ease-in-out infinite") + "</g>")
    # who
    X, W = (p.x, p.cw) if m else (430, p.r - 430)
    y = cy + R + 64 if m else 104
    size = 25 if m else 29
    k = 0
    for line in wrap(CFG["statement"], "display", size, W):
        x = X
        for word in line.split():
            p.add(text(x, y, word, "display", size, INK, extra=f'style="animation:read 12s ease-in-out {k * .16:.2f}s infinite"'))
            x += tw(word + " ", "display", size)
            k += 1
        y += size * 1.13
    y += 12 if m else 14
    col = 82 if m else 96
    for key, val in CFG["facts"]:
        fs = 14 if m else 15.5
        p.add(f'<path d="M{X} {y:.0f}h{W}" stroke="{LINE}"/>', text(X, y + 23, key, "mono", 12, ACCENT))
        t, y2 = para(X + col, y + 23, val, W - col, size=fs, lead=1.3)
        p.add(t)
        y = y2 - fs * 1.3 + 12
    # leave towards the next panel
    o = p.out
    p.add(p.thread(f"M{cx - R * .55:.0f} {cy + R * .86:.0f}C{cx - R:.0f} {cy + R + 40:.0f} {o} {cy + R + (60 if m else 40):.0f} {o} {h}" if not m else
                   f"M{cx - R * .8:.0f} {cy + R * .64:.0f}C{o + 20} {cy + R:.0f} {o} {cy + R + 10:.0f} {o} {cy + R + 80:.0f}V{h}", 2.4, 6))


def needle(x, y, length, angle, anim):
    """Needle with its point at (x, y)."""
    return (f'<g transform="translate({x:.0f} {y:.0f}) rotate({angle})"><g style="animation:{anim}"><path d="M0 0L2.6 {-length * .8:.0f}Q3 {-length} 0 {-length}Q-3 {-length} -2.6 {-length * .8:.0f}Z" fill="#D9DBE1" stroke="#7E818B" stroke-width=".8"/>'
            f'<ellipse cx="0" cy="{-length * .9:.0f}" rx="1.1" ry="{length * .055:.1f}" fill="{ACCENT}"/></g></g>')


# ---------------------------------------------------------------- the year in one line
def year(p):
    m, h = p.m, p.h
    ds = DATA["year"][-365:]
    total = sum(n for _, n in DATA["year"])
    y0 = p.heading(56 if m else 74, "The year, in one line", f"{total:,} contributions. Each day I contributed is a loop: the bigger the day, the bigger the loop.")
    peak = max(ds, key=lambda d: d[1])
    top = max(1, peak[1])
    base, big = h - (74 if m else 82), (62 if m else 104)
    x0, x1 = p.x + 4, p.w - 8 - big * .94
    step = (x1 - x0) / (len(ds) - 1)
    s0, o = p.came, p.out
    d = f"M{s0} 0V{base - 26:.0f}Q{s0} {base} {x0:.1f} {base}"
    ticks, at = "", None
    for i, (date, n) in enumerate(ds):
        x = x0 + i * step
        if n:
            r = max(2.6, big * math.sqrt(n / top))
            d += f"L{x:.1f} {base}a{r * .94:.1f} {r:.1f} 0 0 0 0 {-2 * r:.1f}a{r * .94:.1f} {r:.1f} 0 0 0 0 {2 * r:.1f}"
            if date == peak[0]:
                at = (x, r)
        if date.endswith("-01"):
            mon = datetime.date.fromisoformat(date).strftime("%b")
            if not m or int(date[5:7]) % 2:
                ticks += f'<path d="M{x:.1f} {base + 9}v6" stroke="{MUTED}"/>' + text(x, base + 31, mon, "mono", 10.5 if m else 12, MUTED, "middle" if i > 12 else "start")
    d += f"H{x1:.1f}C{(o + x1) / 2:.0f} {base} {o} {base + 10} {o} {h}"
    p.add(f'<path d="M{x0} {base + 9}H{x1:.0f}" stroke="{LINE}"/>', ticks, p.thread(d, 1.7 if not m else 1.3, 16))
    if at:
        x, r = at
        when = datetime.date.fromisoformat(peak[0]).strftime("%d %B").lstrip("0")
        side = -1 if x > p.w / 2 else 1
        ax, ay = x + side * r * .72, base - r * 1.68
        ex = ax + side * (18 if m else 40)
        an = "end" if side < 0 else "start"
        p.add(f'<path d="M{ax:.0f} {ay:.0f}L{ex:.0f} {ay - 12:.0f}h{side * 10}" fill="none" stroke="{INK}"/>', text(ex + side * 17, ay - 15, f"{peak[1]} on {when}", "display", 16 if m else 22, INK, an),
              text(ex + side * 17, ay + (3 if m else 5), "my biggest day", "body", 12.5 if m else 15, MUTED, an))


# ---------------------------------------------------------------- receipt and spools
def receipt(p):
    m, h = p.m, p.h
    age = (datetime.date.fromisoformat(DATA["year"][-1][0]) - datetime.date.fromisoformat(DATA["since"])).days
    span = (age // 365, "Years on GitHub") if age >= 730 else (max(1, age // 30), "Months on GitHub")
    rows = [("Contributions, all time", f'{DATA["lifetime"]:,}'), ("Days with a contribution", DATA["active_days"]), ("Longest streak, days", DATA["longest_streak"]),
            ("Public repositories", DATA["repos"]), ("Public pull requests merged", DATA["merged_prs"]), (span[1], span[0])]
    if DATA["stars"] >= 10:
        rows.append(("Stars", DATA["stars"]))
    X, W, Y = (p.w / 2 - 158, 316, 44) if m else (92, 330, 54)
    fs = 12.5 if m else 13
    H = 122 + len(rows) * 27 + 84
    p.css += f"@keyframes print{{0%{{transform:translateY({-H}px)}}100%{{transform:none}}}}@keyframes turn{{to{{stroke-dashoffset:-40}}}}"
    s0, o = p.came, p.out
    p.defs += f'<clipPath id="slot"><rect x="{X - 20}" y="{Y}" width="{W + 40}" height="{H + 30}"/></clipPath>'
    zig = "".join(f"L{X + W - (i + .5) * W / 22:.1f} {Y + H + 8}L{X + W - (i + 1) * W / 22:.1f} {Y + H}" for i in range(22))
    paper = f"M{X} {Y}H{X + W}V{Y + H}{zig}Z"
    ink, dim, coral = "#17171A", "#5C5C66", "#C93424"
    body = f'<path d="{paper}" transform="translate(5 8)" fill="#000" opacity=".22"/><path d="{paper}" fill="#FFFFFF" stroke="#000" stroke-opacity=".14" stroke-width=".8"/>'
    body += crest(X + W / 2 - 13, Y + 26, 26, coral) + text(X + W / 2, Y + 76, CFG["username"], "mono", 15, ink, "middle") + text(X + W / 2, Y + 95, "as of " + datetime.date.fromisoformat(DATA["year"][-1][0]).strftime("%d %b %Y"), "mono", 11, dim, "middle")
    y = Y + 122
    body += f'<path d="M{X + 20} {y - 10}h{W - 40}" stroke="{dim}" stroke-dasharray="3 3"/>'
    for i, (k, v) in enumerate(rows):
        y += 25 if i == 0 else 27
        body += text(X + 22, y - 6, k, "mono", fs - 1, ink) + text(X + W - 22, y - 6, str(v), "mono", fs + 1.5, ink, "end")
    y += 8
    body += f'<path d="M{X + 20} {y}h{W - 40}" stroke="{dim}" stroke-dasharray="3 3"/>'
    bits = "".join(f"{ord(c):08b}" for c in CFG["username"])[:96]
    bw = (W - 60) / len(bits)
    body += '<path d="' + "".join(f"M{X + 30 + i * bw:.1f} {y + 16}v30" for i, b in enumerate(bits) if b == "1") + f'" stroke="{ink}" stroke-width="{bw * .86:.2f}"/>'
    p.add(f'<g clip-path="url(#slot)"><g style="animation:print 5s steps(26) backwards">{body}</g></g>',
          f'<rect x="{X - 26}" y="{Y - 14}" width="{W + 52}" height="20" rx="10" fill="{SURFACE2}" stroke="{MUTED}" stroke-opacity=".6"/><path d="M{X - 8} {Y - 3}h{W + 16}" stroke="#000" stroke-opacity=".7" stroke-width="3" stroke-linecap="round"/>'
          f'<circle cx="{X + W + 14}" cy="{Y - 4}" r="2.6" fill="{MINT}" style="animation:breathe 2s ease-in-out infinite"/>')
    # spools
    total = sum(DATA["languages"].values())
    ls = list(DATA["languages"].items())[:4]
    SX, SW, sy = (p.x, p.cw, Y + H + 74) if m else (520, p.r - 520, 88)
    size = 30 if m else 40
    p.add(text(SX, sy, "Thread used", "display", size))
    t, _ = para(SX, sy + 28, "Public code by size. A fuller spool means more of it.", SW, size=14 if m else 16, fill=MUTED)
    p.add(t)
    n = len(ls)
    gap, tones = SW / n, [ACCENT, INK, MUTED, THREAD2]
    by, sh = (sy + 210, 104) if m else (h - 128, 150)
    big = max(v for _, v in ls)
    lane = p.w - (10 if m else 22)
    last = SX + SW - gap * .5
    p.add(p.thread(f"M{s0} 0C{s0} 36 {lane} 30 {lane} 90V{by - sh:.0f}C{lane} {by - sh * .4:.0f} {last + gap * .2:.0f} {by - sh * .2:.0f} {last:.0f} {by - sh * .5:.0f}", 2.4, 6))
    for i, (name, v) in enumerate(ls):
        cx = SX + gap * (i + .5)
        core, full = gap * .11, gap * .40
        r = core + (full - core) * math.sqrt(v / big)
        top = by - sh
        wind = "".join(f"M{cx - r:.1f} {top + 12 + j * 5.2:.1f}Q{cx:.1f} {top + 18 + j * 5.2:.1f} {cx + r:.1f} {top + 12 + j * 5.2:.1f}" for j in range(int((sh - 22) / 5.2)))
        p.defs += f'<linearGradient id="sp{i}"><stop stop-color="#000" stop-opacity=".45"/><stop offset=".32" stop-color="#fff" stop-opacity=".2"/><stop offset="1" stop-color="#000" stop-opacity=".5"/></linearGradient>'
        p.add(f'<ellipse cx="{cx:.1f}" cy="{by + 7}" rx="{full + 8:.1f}" ry="8" fill="#000" opacity="var(--shade)"/>'
              f'<rect x="{cx - r:.1f}" y="{top + 8}" width="{2 * r:.1f}" height="{sh - 14}" rx="4" fill="{tones[i]}"/><path d="{wind}" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="1.1"/>'
              f'<path d="{wind}" transform="translate(0 2)" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width=".9" stroke-dasharray="14 26" style="animation:turn {2.4 + i * .5}s linear infinite"/><rect x="{cx - r:.1f}" y="{top + 8}" width="{2 * r:.1f}" height="{sh - 14}" rx="4" fill="url(#sp{i})"/>'
              + "".join(f'<rect x="{cx - full - 2:.1f}" y="{yy}" width="{2 * full + 4:.1f}" height="11" rx="3" fill="#B87A4B"/><rect x="{cx - full - 2:.1f}" y="{yy}" width="{2 * full + 4:.1f}" height="4" rx="2" fill="#E9B98C" opacity=".75"/>' for yy in (top, by - 9)))
        pct = 100 * v / total
        label = name.replace(" Notebook", "")
        p.add(text(cx, by + 34, label, "body", min(15, fit(label, "body", 15, gap - 6)), INK, "middle"), text(cx, by + 53, f"{pct:.0f}%" if pct >= 1 else "<1%", "mono", 12.5, MUTED, "middle"))
    # the coral spool pays out the thread that continues down the page
    p.add(p.thread(f"M{SX + 6:.0f} {by - 40}C{SX - 70:.0f} {by - 20} {SX - 20:.0f} {h - 46} {SX - 150:.0f} {h - 40}S{o} {h - 50} {o} {h}" if not m else f"M{SX + gap * .14:.0f} {by - 30}C{o - 14} {by + 10} {o} {by + 40} {o} {h}", 2.4, 5))


# ---------------------------------------------------------------- keyboard
def keyboard(p):
    m, h = p.m, p.h
    y0 = p.heading(56 if m else 74, "What’s under my hands", "Bright keys are in use right now. The dim ones I have used before.")
    p.css += "@keyframes down{0%,91%,100%{transform:none}94%,96%{transform:translateY(4px)}}@keyframes hot{0%,91%,100%{opacity:0}94%,96%{opacity:1}}"
    s0, o = p.came, p.out
    rows = CFG["keyboard"]
    X, W = (p.x - 8, p.cw + 16) if m else (p.x, p.cw)
    kh, pad = (54, 10) if m else (66, 16)
    lab = 0 if m else 122
    top = y0 + (8 if m else 6)
    rh = kh + (30 if m else 10)
    H = pad * 2 + rh * len(rows) + (0 if m else kh * .62)
    p.add(p.thread(f"M{s0} 0C{s0} {top * .8:.0f} {X - (10 if m else 26)} {top * .6:.0f} {X - (8 if m else 24)} {top + 60:.0f}S{X + 6} {top + H * .55:.0f} {X + 30} {top + H * .6:.0f}", 2.4, 6))
    p.add(p.thread(f"M{X + W - 30} {top + H * .5:.0f}C{X + W + 44} {top + H * .56:.0f} {o} {h - 60} {o} {h}" if not m else f"M{X + W - 40} {top + H - 20:.0f}C{o} {top + H - 10:.0f} {o} {top + H + 10:.0f} {o} {h}", 2.4, 5))
    p.defs += f'<linearGradient id="case" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#33343A"/><stop offset="1" stop-color="#1E1F23"/></linearGradient><linearGradient id="cap" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#2B2C32"/><stop offset="1" stop-color="#1B1C20"/></linearGradient>'
    p.add(f'<rect x="{X + 4}" y="{top + 14:.0f}" width="{W}" height="{H:.0f}" rx="20" fill="#000" opacity="var(--shade)"/><rect x="{X}" y="{top:.0f}" width="{W}" height="{H:.0f}" rx="18" fill="url(#case)"/>'
          f'<rect x="{X + 6}" y="{top + 6:.0f}" width="{W - 12}" height="{H - 12:.0f}" rx="13" fill="#0A0A0C"/>')

    def cap(x, y, w, inner, hot=None):
        beat = f"{hot[0]:.1f}s linear {hot[1]:.1f}s infinite" if hot else None
        return (f'<rect x="{x:.1f}" y="{y + 4:.1f}" width="{w:.1f}" height="{kh - 4}" rx="9" fill="#050506" stroke="#000"/><g' + (f' style="animation:down {beat}"' if beat else "") + f'><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{kh - 4}" rx="9" fill="url(#cap)" stroke="#fff" stroke-opacity=".13"/>'
                + (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{kh - 4}" rx="9" fill="#6EE7B7" fill-opacity=".22" stroke="#6EE7B7" stroke-width="1.6" opacity="0" style="animation:hot {beat}"/>' if beat else "") + inner + "</g>")
    y, seq = top + pad, 0
    count = max(len(r["keys"]) for r in rows)
    for r, row in enumerate(rows):
        x, g = X + pad, 6 if m else 8
        if m:
            p.add(text(x + 3, y + 16, row["name"], "mono", 11.5, "#FF8F84"))
            y += 24
        else:
            lw = lab + r * 0
            p.add(cap(x, y, lw, text(x + 13, y + kh - 18, row["name"], "mono", 12.5, "#FF8F84")))
            x += lw + g
        kw = (X + W - pad - x - g * (count - 1)) / count
        spare = count - len(row["keys"])
        for j, (ic, label, now) in enumerate(row["keys"]):
            w = kw + (spare * (kw + g) if j == len(row["keys"]) - 1 else 0)
            tone = "#FFFFFF" if now else "#74757F"
            isz = 20 if m else 24
            fs = min(9.6 if m else 12, fit(label, "body", 12, w - 6))
            p.add(cap(x, y, w, icon(ic, x + w / 2 - isz / 2, y + (8 if m else 10), isz, tone) + text(x + w / 2, y + kh - (12 if m else 14), label, "body", fs, "#F4F4F5" if now else "#9A9BA5", "middle"),
                      (7 + p.rnd.uniform(0, 5), p.rnd.uniform(0, 9)) if now else None))
            x += w + g
            seq += 1
        y += rh - (24 if m else 0)
    if not m:
        kh = int(kh * .62)
        sw = W * .5
        p.add(cap(X + W / 2 - sw / 2, y, sw, text(X + W / 2, y + kh / 2 + 2, "ship it", "mono", 12.5, "#C9CAD3", "middle"), (4.2, 1)))


# ---------------------------------------------------------------- projects
def projects_head(p):
    m = p.m
    y = p.heading(56 if m else 74, "Built and shipped", CFG["projects_line"])
    p.add(p.thread(f"M{p.came} 0C{p.came} {p.h * .8:.0f} {p.out} {p.h * .45:.0f} {p.out} {p.h}" if not m else f"M{p.came} 0V62C{p.came} 124 {p.out} 84 {p.out} {p.h}", 2.4, 5))


def shot(name):
    return f"data:image/jpeg;base64,{b64(ROOT / 'data/shots' / (name + '.jpg'))}"


def window(p, x, y, w, href, tilt, art=None):
    """A browser window holding a real screenshot, or drawn artwork."""
    h, bar = w * .625, max(16, w * .045)
    n = p.n = p.n + 1
    p.defs += f'<clipPath id="w{n}"><rect x="{x}" y="{y + bar:.1f}" width="{w}" height="{h:.1f}"/></clipPath>'
    inner = (f'<image href="{href}" x="{x}" y="{y + bar:.1f}" width="{w}" height="{h:.1f}" preserveAspectRatio="xMidYMid slice"/>' if href else art(x, y + bar, w, h))
    return (f'<g transform="rotate({tilt} {x + w / 2:.0f} {y + h / 2:.0f})"><rect x="{x + 6}" y="{y + 16}" width="{w}" height="{h + bar:.1f}" rx="11" fill="#000" opacity="var(--shade)"/>'
            f'<rect x="{x - 1}" y="{y - 1}" width="{w + 2}" height="{h + bar + 2:.1f}" rx="11" fill="#1C1D21" stroke="{MUTED}" stroke-opacity=".5"/>'
            + "".join(f'<circle cx="{x + 13 + 10 * i}" cy="{y + bar / 2:.1f}" r="2.9" fill="{c}"/>' for i, c in enumerate(("#FF5F57", "#FEBC2E", "#28C840")))
            + f'<g clip-path="url(#w{n})">{inner}<g style="animation:pass 9s ease-in-out infinite;transform:translateX({-w}px)"><path d="M{x} {y}h{w * .18:.0f}l{-w * .12:.0f} {h + bar:.0f}h{-w * .18:.0f}Z" fill="#fff" opacity=".1"/></g></g></g>')


def phone(p, x, y, w, href, tilt):
    h = w * 844 / 390
    n = p.n = p.n + 1
    p.defs += f'<clipPath id="w{n}"><rect x="{x}" y="{y}" width="{w}" height="{h:.1f}" rx="{w * .1:.1f}"/></clipPath>'
    return (f'<g transform="rotate({tilt} {x + w / 2:.0f} {y + h / 2:.0f})"><rect x="{x + 5}" y="{y + 12}" width="{w}" height="{h:.1f}" rx="{w * .12:.1f}" fill="#000" opacity="var(--shade)"/>'
            f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8:.1f}" rx="{w * .14:.1f}" fill="#0B0B0D" stroke="#8E9099" stroke-width="1.4"/><g clip-path="url(#w{n})"><image href="{href}" x="{x}" y="{y}" width="{w}" height="{h:.1f}" preserveAspectRatio="xMidYMin slice"/></g></g>')


def art_eva(p):
    """EVA has no screenshots, so this shows what its README documents: a voice, and tools with a permission tier each."""
    def draw(x, y, w, h):
        cx, cy, out = x + w * .27, y + h * .5, f'<rect x="{x}" y="{y:.0f}" width="{w}" height="{h:.0f}" fill="#0B0C10"/>'
        for i in range(9):
            pts = []
            for a in range(0, 361, 5):
                t = math.radians(a)
                r = h * (.17 + .021 * i) * (1 + .11 * math.sin(3 * t + i * .5) + .06 * math.sin(7 * t - i * .8))
                pts.append(f"{r * math.cos(t):.1f} {r * math.sin(t):.1f}")
            out += (f'<g transform="translate({cx:.0f} {cy:.0f})"><path d="M{"L".join(pts)}Z" fill="none" stroke="{"#FF6B5E" if i % 3 else "#FFB3A8"}" stroke-width="1.4" stroke-opacity="{.95 - i * .08:.2f}" '
                    f'style="animation:spin {14 + i * 3}s linear infinite{" reverse" if i % 2 else ""}"/></g>')
        rows = [("app.launch", "normal"), ("screen.inspect", "read"), ("terminal.exec", "sensitive"), ("fs.search", "read"), ("git.commit", "sensitive")]
        fs, lh = w * .030, h * .125
        bx, by = x + w * .53, y + h * .2
        out += f'<rect x="{bx - 10:.0f}" y="{by - lh * .66:.0f}" width="{w * .45:.0f}" height="{lh:.0f}" rx="6" fill="#fff" fill-opacity=".09" style="--lh:{lh:.1f}px;animation:pick 10s steps(1) infinite"/>'
        for i, (a, b) in enumerate(rows):
            out += text(bx, by + i * lh, a, "mono", fs, "#F4F4F5") + text(x + w * .955, by + i * lh, b, "mono", fs * .86, {"read": "#6EE7B7", "normal": "#A4A4AD", "sensitive": "#FF8F84"}[b], "end")
        return out + text(bx, by + 5.15 * lh, "sensitive tools ask first", "body", fs, "#A4A4AD")
    p.css += "@keyframes pick{0%{transform:none}20%{transform:translateY(var(--lh))}40%{transform:translateY(calc(var(--lh)*2))}60%{transform:translateY(calc(var(--lh)*3))}80%{transform:translateY(calc(var(--lh)*4))}}"
    return draw


def project(p, i, info, last):
    m, live = p.m, DATA["projects"].get(info["id"])
    flip = i % 2 == 1
    h = p.h
    p.css += "@keyframes pass{0%,45%{transform:translateX(-110%)}100%{transform:translateX(620px)}}"
    s, o = p.came, p.out
    bow = 150 if m else 330
    side = 1 if flip else -1
    # thread swings behind the window and returns to the middle
    p.add(p.thread(f"M{s} 0C{s} {h * .22:.0f} {s + side * bow:.0f} {h * .2:.0f} {s + side * bow * .8:.0f} {h * .5:.0f}S{o} {h * .8:.0f} {o} {h}" if not m else f"M{s} 0V100C{s} 200 389 140 389 280V{h - 62}C389 {h - 4} {o} {h - 44} {o} {h}", 2.3, 5 + i % 3))
    has_phone = (ROOT / "data/shots" / f'{info["id"]}-phone.jpg').exists()
    href = shot(info["id"]) if (ROOT / "data/shots" / f'{info["id"]}.jpg').exists() else None
    tilt = 1.6 if flip else -1.6
    if m:
        ww = p.cw - (40 if has_phone else 0)
        wx, wy = p.x + (40 if flip and has_phone else 0), 22
        px, py, pw = (p.x - 4 if flip else p.r - 78), wy + 62, 80
        tx, tw_, ty = p.x, p.cw, wy + ww * .67 + (62 if has_phone else 48)
    else:
        ww = 452
        wx, wy = (p.r - ww + 8 if flip else p.x - 8), 26
        px, py, pw = (wx - 44 if flip else wx + ww - 62), wy + 84, 104
        tx, tw_, ty = (p.x if flip else p.x + ww + 72), p.cw - ww - 72, 76
    p.add(f'<g style="animation:float 8s ease-in-out {-i * 1.7:.1f}s infinite">{window(p, wx, wy, ww, href, tilt, art_eva(p) if not href else None)}</g>')
    if has_phone:
        p.add(f'<g style="animation:float 6s ease-in-out {-i * 2.1 - 2:.1f}s infinite">{phone(p, px, py, pw, shot(info["id"] + "-phone"), -tilt * 2.4)}</g>')
    p.add(text(tx, ty, info["title"], "display", fit(info["title"], "display", 30 if m else 36, tw_)))
    t, y = para(tx, ty + (27 if m else 32), info["pitch"], tw_, size=15 if m else 16, fill=MUTED, lead=1.42)
    p.add(t)
    y += 8 if m else 10
    for f in info["facts"]:
        p.add(f'<path d="M{tx + 1:.0f} {y - 5:.0f}h9" stroke="{ACCENT}" stroke-width="2.4" stroke-linecap="round"/>', text(tx + 19, y, f, "body", 14.5 if m else 15.5))
        y += 23 if m else 25
    t, y = para(tx, y + (4 if m else 6), info["stack"], tw_, "mono", 11.5 if m else 12, MUTED, 1.5)
    p.add(t)


def action(p, label, href_label, primary):
    """Link button under a project. Drawn as its own image so each one can carry its own link."""
    p.w, p.x = (p.w // 2), 0
    w, h = p.w, p.h
    s = 6 if p.m else 10
    x, W = (24 if p.m else 56, w - (24 if p.m else 56) - s) if primary else (s, w - (24 if p.m else 56) - s)
    H = h - 26
    p.css += "@keyframes nudge{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}"
    cx = w if primary else 0  # the thread passes on the seam between the two buttons
    p.add(f'<rect x="{x}" y="2" width="{W}" height="{H}" rx="{H / 2}" fill="{INK if primary else BG}" stroke="{INK}" stroke-width="1.4"/>')
    fs = 14.5 if p.m else 16
    lw = tw(label, "body", fs)
    tone = BG if primary else INK
    x0 = x + W / 2 - lw / 2 - 8
    p.add(text(x0, 2 + H / 2 + fs * .34, label, "body", fs, tone), f'<g style="animation:nudge 2.6s ease-in-out infinite"><path d="M{x0 + lw + 9:.1f} {H / 2 + 6:.1f}l8 -8m-7 0h7v7" fill="none" stroke="{tone}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></g>')
    # half of the thread on each side of the seam, so the two images join
    p.add(f'<path d="M{cx} 0V{h}" stroke="{ACCENT}" stroke-width="2.4"/><path d="M{cx} 0V{h}" stroke="{THREAD2}" stroke-width="1" stroke-dasharray="3.2 4.2"/>')


# ---------------------------------------------------------------- goodbye
def talk(p):
    m, w, h = p.m, p.w, p.h
    s = "Let’s talk."
    size = fit(s, "display", 190, p.cw + 6)
    y = 96 + size * .72 if not m else 84 + size * .8
    x = p.x - size * .04
    p.add(text(x, y, s, "display", size))
    u = y + size * .2
    a, b = p.x + 6, p.r - (70 if not m else 44)
    d = (f"M{p.came} 0C{p.came} {y - size * .9:.0f} {p.r + (20 if not m else 10)} {y - size * 1.05:.0f} {p.r + (22 if not m else 10)} {y - size * .35:.0f}S{p.r - 30} {u - 6:.0f} {b - 40:.0f} {u:.0f}"
         f"S{a + (b - a) * .62:.0f} {u + 16:.0f} {a + (b - a) * .5:.0f} {u:.0f}S{a + 40} {u - 12:.0f} {a} {u + 6:.0f}s{8 if m else 20} {26 if m else 34} {60 if m else 130} {22 if m else 30}")
    p.add(p.thread(d, 3 if not m else 2.4, 5))
    ex, ey = a + (68 if m else 150), u + 6 + (22 if m else 30)
    p.css += "@keyframes tug{0%,100%{transform:none}50%{transform:translateY(-9px)}}"
    L = 64 if m else 96
    p.add(needle(ex + L * .9, ey, L, -90, "tug 2.8s ease-in-out infinite"))
    t, _ = para(p.x, h - (40 if m else 26), CFG["goodbye"], p.cw, size=15 if m else 19, fill=MUTED)
    p.add(t)


def link(p, i, label):
    p.w = 100 if p.m else 220
    p.x = 0
    y = 34 if p.m else 40
    fs = 12 if p.m else 15
    p.add(f'<path d="M0 6H{p.w}" stroke="{LINE}"/>', p.tag(p.w / 2, 6, y - 6, label, 3, fs, "", 4 + i * .6, (-2, 1.5, -1, 2)[i % 4]))


def base(p):
    p.add(text(p.w / 2, 26, "Drawn in Python from GitHub data. Follows your light or dark theme.", "body", 11.5 if p.m else 13.5, MUTED, "middle"))


# ---------------------------------------------------------------- assemble
def sequence():
    """(name, desktop height, phone height, draw, alt text, link, images per row)"""
    total = sum(n for _, n in DATA["year"])
    facts = " ".join(f"{k}: {v}." for k, v in CFG["facts"])
    tools = "; ".join(f'{r["name"]}: {", ".join(k[1] for k in r["keys"])}' for r in CFG["keyboard"])
    seq = [("hero", 776, 660, hero, f'{CFG["name"]}, {CFG["role"]}. {CFG["tagline"]}', None, 1),
           ("identity", 520, 776, identity, f'{CFG["statement"]} {facts}', None, 1),
           ("year", 440, 344, year, f"{total:,} contributions in the last year, drawn as one thread with a loop for every working day.", None, 1),
           ("receipt", 490, 780, receipt, f'GitHub receipt: {DATA["lifetime"]:,} contributions, {DATA["active_days"]} active days, longest streak {DATA["longest_streak"]} days, {DATA["repos"]} public repositories, {DATA["merged_prs"]} public pull requests merged. Main languages: {", ".join(list(DATA["languages"])[:4])}.', None, 1),
           ("keyboard", 652, 640, keyboard, f"Tools I use. {tools}.", None, 1),
           ("projects", 144, 130, projects_head, "Built and shipped. " + CFG["projects_line"], None, 1)]
    for i, info in enumerate(CFG["projects"]):
        links = [(a, u) for a, u in info["links"]]
        seq.append((f'project-{info["id"]}', 392, 530 if (ROOT / "data/shots" / f'{info["id"]}-phone.jpg').exists() else 506, lambda p, i=i, info=info: project(p, i, info, i == len(CFG["projects"]) - 1), f'{info["title"]}. {info["pitch"]} Built with {info["stack"]}.', links[0][1], 1))
        for j, (label, url) in enumerate(links):
            seq.append((f'go-{info["id"]}-{j}', 72, 68, lambda p, label=label, j=j: action(p, label, "", j == 0), f'{info["title"]}: {label}', url, 2))
    seq.append(("talk", 420, 290, talk, f'Let’s talk. {CFG["goodbye"]}', None, 1))
    for i, (label, url) in enumerate(CFG["links"]):
        seq.append((f"link-{i}", 92, 82, lambda p, i=i, label=label: link(p, i, label), label, url, len(CFG["links"])))
    seq.append(("base", 50, 48, base, "Drawn in Python from GitHub data.", None, 1))
    return seq


def main():
    seq, assets, files = sequence(), ROOT / "assets", {}
    assets.mkdir(exist_ok=True)
    for mobile, theme in ((m, t) for m in (False, True) for t in THEMES):
        came = 0
        for name, hd, hm, draw, alt, _, _ in seq:
            p = Panel(name, hm if mobile else hd, mobile, alt, came, theme)
            draw(p)
            if not name.startswith(("go-", "link-", "base")):
                came = p.out
            key, svg = f'{name}{"-mobile" if mobile else ""}{theme}', p.svg()
            # the content hash gives every change a new address, so nobody sees a cached old number
            files[key] = f"{key}.{hashlib.sha256(svg.encode()).hexdigest()[:8]}.svg"
            (assets / files[key]).write_text(svg)
    for f in assets.glob("*.svg"):
        if f.name not in files.values():
            f.unlink()
    write_readme(seq, files)


def write_readme(seq, files):
    pics = ""
    for name, _, _, _, alt, link_, per in seq:
        pic = (f'<picture><source media="(prefers-color-scheme: light) and (max-width: 600px)" srcset="assets/{files[name + "-mobile-light"]}"><source media="(max-width: 600px)" srcset="assets/{files[name + "-mobile"]}">'
               f'<source media="(prefers-color-scheme: light)" srcset="assets/{files[name + "-light"]}">'
               f'<img src="assets/{files[name]}" width="{100 // per}%" align="top" alt="{escape(alt)}"></picture>')
        pics += f'<a href="{escape(link_)}">{pic}</a>' if link_ else pic
    lines = [f'<p align="center">{pics}</p>', "", "<details>", "<summary>Read this page as plain text</summary>", "", f'**{CFG["name"]}, {CFG["role"]}.** {CFG["tagline"]}', "", CFG["statement"], ""]
    lines += [f"- **{k}:** {v}" for k, v in CFG["facts"]] + ["", "**Tools**", ""]
    lines += [f'- **{r["name"]}:** {", ".join(k[1] for k in r["keys"])}' for r in CFG["keyboard"]] + ["", "**Projects**", ""]
    lines += [f'- **{i["title"]}:** {i["pitch"]} ' + " · ".join(f"[{a}]({u})" for a, u in i["links"]) for i in CFG["projects"]]
    lines += ["", "**Find me:** " + ", ".join(f"[{l}]({u})" for l, u in CFG["links"]), "", "</details>", ""]
    (ROOT / "README.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
    print(f'{len(list((ROOT / "assets").glob("*.svg")))} files, {sum(f.stat().st_size for f in (ROOT / "assets").glob("*.svg")) // 1024} KB')
