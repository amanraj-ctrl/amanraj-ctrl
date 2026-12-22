#!/usr/bin/env python3
"""Draw every SVG and write README.md from config/profile.json and data/. Standard library only.

The page is one continuous descent: panels are stacked with no gap, and each one paints its slice of a
single background gradient, dot grid and shaft, so the seams disappear.
"""
import base64, calendar, datetime, json, math, pathlib, random, struct, zlib
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config/profile.json").read_text())
DATA = json.loads((ROOT / "data/github.json").read_text())
FONTS = ROOT / "scripts/fonts"
WIDTHS = json.loads((FONTS / "widths.json").read_text())
HERO = json.loads((FONTS / "hero-glyphs.json").read_text())
ICONS = json.loads((ROOT / "scripts/icons.json").read_text())
C = CFG["colors"]
INK, MUTE, CYAN, BLUE, VIOLET, MAGENTA = (C[k] for k in ("ink", "mute", "cyan", "blue", "violet", "magenta"))
FAMILY = {"display": "'D','Arial Black',Arial,sans-serif", "body": "'B','Segoe UI',Helvetica,Arial,sans-serif",
          "mono": "'M',ui-monospace,Menlo,Consolas,monospace"}


# ---------------------------------------------------------------- text and colour helpers
def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


FACES = "".join(f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{b64(FONTS / (k + '.woff2'))}) format('woff2')}}"
                for n, k in (("D", "display"), ("B", "body"), ("M", "mono")))


def tw(s, font, size, track=0):
    return sum(WIDTHS[font].get(c, .6) for c in s) * size + track * len(s)


def wrap(s, font, size, width):
    lines, cur = [], ""
    for word in s.split():
        if cur and tw(cur + " " + word, font, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return lines + [cur]


def text(x, y, s, font="body", size=15, fill=INK, anchor="start", track=0, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAMILY[font]}" font-size="{size}" fill="{fill}"'
            + (f' text-anchor="{anchor}"' if anchor != "start" else "") + (f' letter-spacing="{track}"' if track else "")
            + f' {extra}>{escape(s)}</text>')


def para(x, y, s, width, font="body", size=15, fill=INK, lead=1.5, extra=""):
    """Wrapped text. Returns (svg, y of the baseline after the last line)."""
    out = ""
    for line in wrap(s, font, size, width):
        out += text(x, y, line, font, size, fill, extra=extra)
        y += size * lead
    return out, y


def mix(a, b, t):
    pa, pb = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(pa, pb))


def ramp(stops, t):
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            return mix(ca, cb, max(0, (t - a) / (b - a)))
    return stops[-1][1]


def icon(name, x, y, size, fill, extra=""):
    if name == "linkedin":  # simple-icons no longer ships this mark, so it is plain type
        return text(x + size / 2, y + size * .86, "in", "display", size * .98, fill, "middle")
    if name == "portfolio":
        s = size / 24
        return (f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="none" stroke="{fill}" stroke-width="2">'
                '<circle cx="12" cy="12" r="10.5"/><ellipse cx="12" cy="12" rx="4.6" ry="10.5"/><path d="M1.5 12h21"/></g>')
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.3f})" d="{ICONS[name]}" fill="{fill}" {extra}/>'


# ---------------------------------------------------------------- panel frame
CSS = """
.o{transform-box:fill-box;transform-origin:center}
@keyframes fall{from{transform:translateY(-120px)}to{transform:translateY(var(--h))}}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes back{to{transform:rotate(-360deg)}}
@keyframes flow{to{stroke-dashoffset:-100}}
@keyframes breathe{0%,100%{opacity:.35}50%{opacity:1}}
@keyframes ping{0%{transform:scale(.5);opacity:.9}80%,100%{transform:scale(2.1);opacity:0}}
@keyframes rise{0%{transform:translateY(0);opacity:0}15%,70%{opacity:var(--o,.7)}100%{transform:translateY(-90px);opacity:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


class Panel:
    def __init__(self, name, h, y0, total, mobile, alt):
        self.name, self.h, self.y0, self.total, self.m, self.alt = name, h, y0, total, mobile, alt
        self.w = 400 if mobile else 880
        self.sx = 20 if mobile else 44          # shaft centre
        self.x = 46 if mobile else 100          # content left edge
        self.r = self.w - (16 if mobile else 40)  # content right edge
        self.cw = self.r - self.x
        self.rnd = random.Random(name)
        self.defs, self.css, self.body = "", "", ""

    def add(self, *parts):
        self.body += "".join(parts)

    def shaft(self, top=0, bottom=None):
        bottom = self.h if bottom is None else bottom
        x, first = self.sx, -(self.y0 % 40)
        ticks = "".join(f"M{x - 9} {y}h5" + f"M{x + 4} {y}h5" for y in range(first, self.h + 1, 20) if top < y < bottom)
        speed = 150
        dur = (self.h + 240) / speed
        self.defs += (f'<linearGradient id="pulse" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{CYAN}" stop-opacity="0"/>'
                      f'<stop offset=".9" stop-color="{CYAN}"/><stop offset="1" stop-color="#fff"/></linearGradient>'
                      f'<clipPath id="sh"><rect x="{x - 4}" y="{top}" width="8" height="{bottom - top}"/></clipPath>')
        pulses = "".join(f'<rect x="{x - 1.25}" y="0" width="2.5" height="110" fill="url(#pulse)" style="--h:{self.h + 120}px;'
                         f'animation:fall {dur:.1f}s linear {-dur * i / 2:.1f}s infinite"/>' for i in range(2))
        self.add(f'<path d="M{x - 4} {top}V{bottom}M{x + 4} {top}V{bottom}" stroke="{BLUE}" stroke-opacity=".55"/>'
                 f'<path d="{ticks}" stroke="{MUTE}" stroke-opacity=".35"/><g clip-path="url(#sh)">{pulses}</g>')

    def station(self, y, level):
        """Numbered stop on the shaft: how many floors below the surface this section sits."""
        x, r = self.sx, 13 if self.m else 19
        self.add(f'<circle class="o" cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{CYAN}" style="animation:ping 4s ease-out infinite"/>'
                 f'<circle cx="{x}" cy="{y}" r="{r}" fill="#060A18" stroke="{CYAN}" stroke-width="1.4"/>',
                 text(x, y + (4 if self.m else 5), f"−{level}", "mono", 11 if self.m else 14, CYAN, "middle"),
                 f'<path d="M{x + r} {y}H{self.x - 8}" stroke="{CYAN}" stroke-opacity=".6"/>')

    def heading(self, y, level, title, sub):
        size = 22 if self.m else 30
        size = round(min(size, size * self.cw / tw(title, "display", size)), 1)
        self.station(y, level)
        self.add(text(self.x, y + size * .36, title, "display", size))
        if self.m:
            t, _ = para(self.x, y + 34, sub, self.cw, size=13, fill=MUTE, lead=1.4)
            self.add(t)
        else:
            self.add(text(self.x, y + 40, sub, "body", 15, MUTE))

    def motes(self, n, y1, y2, x1=None, color=CYAN):
        out = ""
        for _ in range(n):
            x, y = self.rnd.uniform(x1 or self.x, self.r), self.rnd.uniform(y1, y2)
            out += (f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{self.rnd.uniform(.7, 1.9):.1f}" fill="{color}" opacity=".4" style="--o:{self.rnd.uniform(.3, .85):.2f};'
                    f'animation:rise {self.rnd.uniform(7, 14):.1f}s linear {-self.rnd.uniform(0, 14):.1f}s infinite"/>')
        self.add(out)

    def background(self):
        cuts = sorted({0, self.h, *(s * self.total - self.y0 for s, _ in C["depth"] if 0 < s * self.total - self.y0 < self.h)})
        stops = "".join(f'<stop offset="{y / self.h:.4f}" stop-color="{ramp(C["depth"], (y + self.y0) / self.total)}"/>' for y in cuts)
        return (f'<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>'
                f'<pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse" y="{-(self.y0 % 20)}">'
                f'<circle cx="10" cy="10" r=".7" fill="{BLUE}" opacity=".28"/></pattern>',
                f'<rect width="{self.w}" height="{self.h}" fill="url(#bg)"/><rect width="{self.w}" height="{self.h}" fill="url(#dots)"/>')

    def svg(self):
        defs, bg = self.background()
        clip = {"hero": f"M0 {self.h}V18Q0 0 18 0H{self.w - 18}Q{self.w} 0 {self.w} 18V{self.h}Z",
                "base": f"M0 0H{self.w}V{self.h - 18}Q{self.w} {self.h} {self.w - 18} {self.h}H18Q0 {self.h} 0 {self.h - 18}Z"}.get(self.name)
        body = bg + self.body
        if clip:
            defs += f'<clipPath id="round"><path d="{clip}"/></clipPath>'
            body = f'<g clip-path="url(#round)">{body}</g>'
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" preserveAspectRatio="none" role="img" '
                f'aria-labelledby="t"><title id="t">{escape(self.alt)}</title><style>{FACES}{CSS}{self.css}</style>'
                f'<defs>{defs}{self.defs}</defs>{body}</svg>\n')


# ---------------------------------------------------------------- avatar
def crest_cells():
    """GitHub's default avatar is a 5x5 pattern unique to the account. Return its filled cells, or None for a real photo."""
    raw = (ROOT / CFG["portrait"]).read_bytes() if CFG["portrait"] else (ROOT / "data/avatar.img").read_bytes()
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


def crest(x, y, size, fill, animate=False):
    s = size / 5
    out = ""
    for cx, cy in MARK:
        anim = f' style="animation:cell 5s ease-in-out {(cx + cy) * .16:.2f}s infinite"' if animate else ""
        out += f'<rect x="{x + cx * s:.2f}" y="{y + cy * s:.2f}" width="{s * .92:.2f}" height="{s * .92:.2f}" fill="{fill}"{anim}/>'
    return out


# ---------------------------------------------------------------- 0 surface
def glyph(c, x, base, k):
    """Outline of one hero letter: (path, on-curve points, handles)."""
    d, pts, handles = "", [], []
    fx = lambda p: (x + p[0] * k, base - p[1] * k)
    cur = None
    for op, args in HERO["glyphs"][c]["ops"]:
        if op in ("moveTo", "lineTo"):
            cur = fx(args[0])
            d += f'{"M" if op == "moveTo" else "L"}{cur[0]:.1f} {cur[1]:.1f}'
            pts.append(cur)
        elif op == "qCurveTo":
            ctl = [fx(a) for a in args]
            for i, q in enumerate(ctl[:-1]):
                nxt = ctl[-1] if i == len(ctl) - 2 else ((q[0] + ctl[i + 1][0]) / 2, (q[1] + ctl[i + 1][1]) / 2)
                d += f"Q{q[0]:.1f} {q[1]:.1f} {nxt[0]:.1f} {nxt[1]:.1f}"
                handles.append((cur, q, nxt))
                cur = nxt
            pts.append(cur)
        else:
            d += "Z"
    return d, pts, handles


def word(s, x, base, width):
    adv = lambda c: HERO["upm"] * .24 if c == " " else HERO["glyphs"][c]["adv"]
    k = width / sum(map(adv, s))
    out = []
    for c in s:
        if c != " ":
            out.append((*glyph(c, x, base, k), x + adv(c) * k / 2))
        x += adv(c) * k
    return out, HERO["cap"] * k


def hero(p):
    m, w, h = p.m, p.w, p.h
    if m:
        top, cap1 = word("AMAN", 46, 0, 338)
        low, _ = word("RAJ", 46, 0, 338 * .78)
        water = 262
        top, cap1 = word("AMAN", 46, water - 5, 338)
        low, cap2 = word("RAJ", 46, water + 6 + _, 338 * .78)
        bottom = water + 6 + cap2
    else:
        _, cap = word("AMAN RAJ", 96, 0, 748)
        water = 262
        bottom = water + cap * .5
        top, _ = word("AMAN RAJ", 96, bottom, 748)
        low = top
    solid = "".join(g[0] for g in top)
    wire = "".join(g[0] for g in low)

    # sky
    p.defs += (f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#050716"/><stop offset=".55" stop-color="#0B1547"/>'
               f'<stop offset="1" stop-color="#1D3D9A"/></linearGradient>'
               f'<radialGradient id="sun" cx=".5" cy="1" r=".6" gradientTransform="matrix(1 0 0 .55 0 .45)"><stop stop-color="{CYAN}" stop-opacity=".75"/>'
               f'<stop offset=".45" stop-color="{BLUE}" stop-opacity=".3"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
               f'<linearGradient id="holo" x1="0" y1="0" x2="1" y2=".25"><stop stop-color="#fff"/><stop offset=".3" stop-color="#C9F6FF"/>'
               f'<stop offset=".55" stop-color="#B9B4FF"/><stop offset=".78" stop-color="#FFC4E2"/><stop offset="1" stop-color="#E9FBFF"/></linearGradient>'
               f'<linearGradient id="deep" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#0B2A66"/><stop offset=".5" stop-color="{ramp(C["depth"], .05)}" stop-opacity=".6"/>'
               f'<stop offset="1" stop-color="{ramp(C["depth"], h / p.total)}" stop-opacity="0"/></linearGradient>'
               f'<clipPath id="above"><rect width="{w}" height="{water}"/></clipPath>'
               f'<clipPath id="below"><rect y="{water}" width="{w}" height="{h - water}"/></clipPath>'
               f'<clipPath id="name"><path d="{solid}"/></clipPath>'
               f'<filter id="soft" x="-10%" y="-20%" width="120%" height="140%"><feGaussianBlur stdDeviation="9 5"/></filter>'
               f'<linearGradient id="shine"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    p.css += """
@keyframes drift{0%,100%{transform:translateX(-26px) scaleY(.94);opacity:.72}50%{transform:translateX(30px) scaleY(1.07);opacity:1}}
@keyframes tw{0%,100%{opacity:.15}50%{opacity:.95}}
@keyframes shine{0%,35%{transform:translateX(-260px) skewX(-18deg)}75%,100%{transform:translateX(1100px) skewX(-18deg)}}
@keyframes swell{0%{transform:scale(.55);opacity:0}25%{opacity:.75}100%{transform:scale(1.25);opacity:0}}
@keyframes lap{0%,100%{transform:translateX(-14px)}50%{transform:translateX(14px)}}
@keyframes node{0%,100%{fill:#071430}50%{fill:#4DE8FF}}
"""
    p.add(f'<rect width="{w}" height="{water}" fill="url(#sky)"/>')
    p.add("".join(f'<circle cx="{p.rnd.uniform(0, w):.0f}" cy="{p.rnd.uniform(0, water * .8):.0f}" r="{p.rnd.choice([.6, .8, 1, 1.5])}" fill="#fff" opacity=".6" '
                  f'style="animation:tw {p.rnd.uniform(3, 8):.1f}s ease-in-out {-p.rnd.uniform(0, 8):.1f}s infinite"/>' for _ in range(34 if m else 70)))
    # aurora: curtains built from vertical rays
    for i, (c1, c2, base, amp, tall, dur) in enumerate([(VIOLET, MAGENTA, 126, 20, 120, 19), (CYAN, VIOLET, 176, 26, 140, 14)]):
        p.defs += (f'<linearGradient id="au{i}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{c2}" stop-opacity="0"/><stop offset=".5" stop-color="{c2}" stop-opacity=".42"/>'
                   f'<stop offset=".88" stop-color="{c1}" stop-opacity=".8"/><stop offset="1" stop-color="{c1}" stop-opacity="0"/></linearGradient>')
        rays, step = "", 13
        for x in range(-60, w + 60, step):
            u = x / 880
            foot = base + amp * math.sin(u * 7 + i * 2) + amp * .5 * math.sin(u * 17 + i)
            t = tall * (.55 + .45 * abs(math.sin(u * 9.5 + i * 1.7))) * p.rnd.uniform(.75, 1.1)
            rays += f'<rect x="{x}" y="{foot - t:.0f}" width="{step + 1}" height="{t:.0f}" fill="url(#au{i})" opacity="{p.rnd.uniform(.45, 1):.2f}"/>'
        p.add(f'<g class="o" style="animation:drift {dur}s ease-in-out infinite"><g filter="url(#soft)">{rays}</g></g>')
    p.add(f'<rect y="{water - 170}" width="{w}" height="170" fill="url(#sun)"/>')
    p.add(f'<rect y="{water}" width="{w}" height="{h - water}" fill="url(#deep)"/>')
    # rings spreading over the water around the name
    cx, rx = (w / 2 + (14 if m else 26)), (190 if m else 430)
    p.add("".join(f'<ellipse class="o" cx="{cx}" cy="{water}" rx="{rx}" ry="{rx * .13:.0f}" fill="none" stroke="{CYAN}" stroke-width="1" '
                  f'style="animation:swell 12s linear {-4 * i}s infinite"/>' for i in range(3)))
    orbit = [(rx * .98, rx * .15, 17, CYAN, 0), (rx * .8, rx * .21, 23, MAGENTA, -9)]

    def rings(clip):
        return f'<g clip-path="url(#{clip})">' + "".join(
            f'<ellipse cx="{cx}" cy="{water}" rx="{a:.0f}" ry="{b:.0f}" fill="none" stroke="{c}" stroke-opacity=".28"/>'
            f'<ellipse cx="{cx}" cy="{water}" rx="{a:.0f}" ry="{b:.0f}" fill="none" stroke="{c}" stroke-width="1.6" pathLength="100" stroke-dasharray="7 93" stroke-opacity=".8" style="animation:flow {d}s linear {o}s infinite"/>'
            f'<ellipse cx="{cx}" cy="{water}" rx="{a:.0f}" ry="{b:.0f}" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" pathLength="100" stroke-dasharray=".01 99.99" stroke-dashoffset="-7" style="animation:flow7 {d}s linear {o}s infinite"/>'
            for a, b, c, d, o in orbit) + "</g>"
    p.css += "@keyframes flow7{from{stroke-dashoffset:-7}to{stroke-dashoffset:-107}}"
    p.add(rings("above"))
    # the half people see
    p.add(f'<g clip-path="url(#above)"><path d="{solid}" fill="url(#holo)"/><g clip-path="url(#name)"><rect x="0" y="0" width="170" height="{water}" fill="url(#shine)" '
          f'style="animation:shine 9s ease-in-out infinite;transform:translateX(-260px)"/></g></g>')
    # the half nobody screenshots: construction lines, anchors, handles, live current
    nodes = "".join(f'<rect x="{x - 2.2:.1f}" y="{y - 2.2:.1f}" width="4.4" height="4.4" fill="#071430" stroke="#fff" stroke-width=".9" '
                    f'style="animation:node {p.rnd.uniform(3, 6):.1f}s ease-in-out {-p.rnd.uniform(0, 6):.1f}s infinite"/>'
                    for g in low for x, y in g[1] if y > water + 4)
    hand = "".join(f"M{a[0]:.1f} {a[1]:.1f}L{q[0]:.1f} {q[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" for g in low for a, q, b in g[2] if min(a[1], b[1]) > water)
    p.add(f'<g clip-path="url(#below)"><path d="{wire}" fill="{BLUE}" fill-opacity=".24" stroke="{CYAN}" stroke-width="1.7" stroke-opacity=".9"/>'
          f'<path d="{hand}" fill="none" stroke="{MAGENTA}" stroke-width=".8" stroke-opacity=".8"/>'
          + "".join(f'<path d="{sub}Z" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" pathLength="100" stroke-dasharray="4 96" style="animation:flow {5 + i % 3}s linear {-i * .8:.1f}s infinite"/>'
                    for i, sub in enumerate(s for g in low for s in g[0].split("Z") if s))
          + f'{nodes}</g>')
    p.add(rings("below"))
    # waterline
    p.defs += f'<linearGradient id="wl"><stop stop-color="{CYAN}" stop-opacity="0"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>'
    p.add(f'<rect y="{water - .8}" width="{w}" height="1.6" fill="url(#wl)"/>')
    glint = "".join(f"M{p.rnd.uniform(0, w):.0f} {water + 4 + p.rnd.uniform(0, 12):.0f}h{p.rnd.uniform(8, 46):.0f}" for _ in range(30 if m else 60))
    p.add(f'<path d="{glint}" stroke="#BFF4FF" stroke-opacity=".4" style="animation:lap 7s ease-in-out infinite"/>')
    # current from every letter gathers in a bus and drops into the shaft
    bus = ""
    for i, g in enumerate(low):
        x, y = g[3], bottom + 9 + (len(low) - 1 - i) * (3.4 if m else 4)
        d = f"M{x:.0f} {bottom + 2:.0f}V{y - 5:.1f}L{x - 5:.0f} {y:.1f}H{p.sx + 9}L{p.sx} {y + 9:.1f}"
        bus += (f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-opacity=".7"/><path d="{d}" fill="none" stroke="{CYAN}" stroke-width="1.8" pathLength="100" '
                f'stroke-dasharray="9 91" stroke-linecap="round" style="animation:flow {3.6 + i * .35:.2f}s linear {-i * .9:.1f}s infinite"/>')
    p.add(bus)
    p.shaft(top=round(bottom + 18))
    # words
    y = bottom + (62 if m else 86)
    if m:
        t, y = para(p.x, y, CFG["tagline"], p.cw, "display", 19, lead=1.3)
        p.add(t)
        y += 8
    else:
        fit = min(28, 25 * p.cw / tw(CFG["tagline"], "display", 25))
        p.add(text(p.x, y, CFG["tagline"], "display", round(fit, 1)))
        y += 36
    size = 12 if m else 15
    lead = "Lately: "
    p.add(text(p.x, y, lead, "mono", size, MUTE))
    lx, n, cyc = p.x + tw(lead, "mono", size), len(CFG["lately"]), 4
    p.css += f"@keyframes cur{{50%{{opacity:0}}}}"
    for i, s in enumerate(CFG["lately"]):
        wid, a, b = tw(s, "mono", size), 100 * i / n, 100 * (i + 1) / n
        on = 100 / n
        first = "0%," if i == 0 else f"0%,{a:.2f}%{{transform:scaleX(0)}}"
        p.css += (f"@keyframes ty{i}{{{first if i else ''}{a + (0 if i == 0 else .01):.2f}%{{transform:scaleX(0)}}{a + on * .3:.2f}%,{b - on * .12:.2f}%{{transform:scaleX(1)}}{b - .01:.2f}%,100%{{transform:scaleX(0)}}}}"
                  f"@keyframes cx{i}{{0%,{a:.2f}%{{opacity:0;transform:translateX(0)}}{a + .01:.2f}%{{opacity:1;transform:translateX(0)}}{a + on * .3:.2f}%,{b - on * .12:.2f}%{{opacity:1;transform:translateX({wid + 3:.0f}px)}}"
                  f"{b - .01:.2f}%{{opacity:1;transform:translateX(0)}}{min(b, 99.99):.2f}%,100%{{opacity:0;transform:translateX(0)}}}}")
        # with motion off the first phrase stays visible and the others stay hidden
        rest = "" if i == 0 else "transform:scaleX(0);"
        p.defs += (f'<clipPath id="ty{i}"><rect x="{lx:.1f}" y="{y - size - 2:.1f}" width="{wid + 1:.1f}" height="{size * 1.6:.1f}" '
                   f'style="transform-origin:{lx:.1f}px 0;{rest}animation:ty{i} {n * cyc}s linear infinite"/></clipPath>')
        p.add(f'<g clip-path="url(#ty{i})">{text(lx, y, s, "mono", size, CYAN)}</g>'
              f'<rect x="{lx + 1:.1f}" y="{y - size:.1f}" width="{size * .5:.1f}" height="{size * 1.25:.1f}" fill="{CYAN}" opacity="0" style="animation:cx{i} {n * cyc}s linear infinite"/>')
    p.motes(12 if m else 26, bottom + 40, h, color="#BFF4FF")
    # top bar
    pad = 20 if m else 34
    p.add(crest(pad, 24, 20, INK), text(pad + 32, 39, CFG["username"], "mono", 12 if m else 13, INK))
    label = "system online"
    lw = tw(label, "mono", 12 if m else 13)
    p.add(text(w - pad, 39, label, "mono", 12 if m else 13, INK, "end"),
          f'<circle cx="{w - pad - lw - 13:.0f}" cy="35" r="4" fill="{CYAN}" style="animation:breathe 2.4s ease-in-out infinite"/>'
          f'<circle class="o" cx="{w - pad - lw - 13:.0f}" cy="35" r="4" fill="none" stroke="{CYAN}" style="animation:ping 2.4s ease-out infinite"/>')


# ---------------------------------------------------------------- 1 identity
def identity(p):
    m = p.m
    p.shaft()
    p.heading(44, 1, "At the controls", "One developer, one access pass, valid on every floor.")
    cx, cy, R = (p.x + p.cw / 2, 258, 88) if m else (232, 266, 104)
    p.defs += (f'<radialGradient id="halo"><stop offset=".45" stop-color="{BLUE}" stop-opacity=".55"/><stop offset=".75" stop-color="{VIOLET}" stop-opacity=".16"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>'
               f'<clipPath id="face"><circle r="{R}"/></clipPath>'
               f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{CYAN}" stop-opacity="0"/><stop offset=".92" stop-color="{CYAN}" stop-opacity=".45"/><stop offset="1" stop-color="#fff"/></linearGradient>'
               f'<linearGradient id="cr" gradientUnits="userSpaceOnUse" x1="{-R}" y1="{-R}" x2="{R}" y2="{R}"><stop stop-color="#E9FBFF"/><stop offset=".45" stop-color="{CYAN}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>'
               f'<radialGradient id="well"><stop stop-color="#12297A"/><stop offset="1" stop-color="#070C22"/></radialGradient>')
    p.css += f"""
@keyframes scan{{0%{{transform:translateY({-R * 1.6:.0f}px)}}50%{{transform:translateY({R * 1.05:.0f}px)}}50.01%,100%{{transform:translateY({R * 1.3:.0f}px)}}}}
@keyframes cell{{0%,70%,100%{{opacity:1}}82%{{opacity:.45}}}}
@keyframes sheen{{0%,55%{{transform:translateX(-200px) skewX(-20deg)}}85%,100%{{transform:translateX(700px) skewX(-20deg)}}}}
"""
    seg = lambda r, dash, col, wd, anim, op=1: (f'<circle r="{r:.0f}" fill="none" stroke="{col}" stroke-width="{wd}" stroke-opacity="{op}" pathLength="360" stroke-dasharray="{dash}" style="animation:{anim} linear infinite"/>')
    if CELLS is None:
        src = ROOT / CFG["portrait"] if CFG["portrait"] else ROOT / "data/avatar.img"
        kind = "png" if src.read_bytes()[:4] == b"\x89PNG" else "webp" if src.read_bytes()[8:12] == b"WEBP" else "jpeg"
        face = f'<image href="data:image/{kind};base64,{b64(src)}" x="{-R}" y="{-R}" width="{2 * R}" height="{2 * R}" preserveAspectRatio="xMidYMid slice"/>'
    else:
        s = R * 1.12
        ghost = "".join(f'<g transform="translate({d} {d * .55:.1f})" opacity="{o}">{crest(-s / 2, -s / 2, s, c)}</g>' for d, o, c in ((9, .22, MAGENTA), (6, .35, VIOLET), (3, .5, BLUE)))
        face = f'<circle r="{R}" fill="url(#well)"/>{ghost}{crest(-s / 2, -s / 2, s, "url(#cr)", True)}'
    orb = ["typescript", "react", "nodedotjs", "python", "mongodb", "docker"]
    ro, chip = R * 1.42, 13 if m else 16
    sats = "".join(f'<g transform="rotate({i * 60})"><g transform="translate({ro:.0f} 0) rotate({-i * 60})"><g style="animation:back 48s linear infinite">'
                   f'<circle r="{chip}" fill="#0A1130" stroke="{CYAN}" stroke-opacity=".7"/>{icon(n, -chip * .55, -chip * .55, chip * 1.1, INK)}</g></g></g>' for i, n in enumerate(orb))
    dots = "".join(f'<circle cx="{(R * a) * math.cos(t):.0f}" cy="{(R * a) * math.sin(t):.0f}" r="{p.rnd.uniform(.8, 2):.1f}" fill="{CYAN}" style="animation:breathe {p.rnd.uniform(2, 6):.1f}s ease-in-out {-p.rnd.uniform(0, 6):.1f}s infinite"/>'
                   for a, t in ((p.rnd.uniform(1.12, 1.7), p.rnd.uniform(0, 6.28)) for _ in range(26)))
    p.add(f'<g transform="translate({cx} {cy})"><circle r="{R * 1.75:.0f}" fill="url(#halo)"/>{dots}'
          + seg(R * 1.42, "1 0", BLUE, 1, "spin 60s", .4)
          + seg(R * 1.27, ".6 2.4", CYAN, 7, "spin 80s", .55) + seg(R * 1.17, "70 20 8 22", VIOLET, 2.5, "back 22s", .95)
          + seg(R * 1.08, "46 314", "#fff", 2, "spin 7s")
          + f'<g clip-path="url(#face)">{face}<rect x="{-R}" y="{-R * .5:.0f}" width="{2 * R}" height="{R * .6:.0f}" fill="url(#scan)" opacity=".8" style="animation:scan 7s ease-in-out infinite;transform:translateY({R * 1.3:.0f}px)"/></g>'
          f'<circle r="{R}" fill="none" stroke="{CYAN}" stroke-width="1.5"/>'
          + "".join(f'<path d="M{R * .98:.0f} {R * 1.16:.0f}H{R * 1.16:.0f}V{R * .98:.0f}" fill="none" stroke="#fff" stroke-width="2" transform="rotate({a})"/>' for a in (0, 90, 180, 270))
          + f'<g style="animation:spin 48s linear infinite">{sats}</g></g>')
    # access pass
    X, Y, W, H = (p.x, 410, p.cw, 346) if m else (424, 112, p.r - 424, 312)
    p.defs += (f'<linearGradient id="glass" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#1A2B6B" stop-opacity=".85"/><stop offset=".6" stop-color="#101842" stop-opacity=".8"/><stop offset="1" stop-color="#2A1658" stop-opacity=".85"/></linearGradient>'
               f'<linearGradient id="foil"><stop stop-color="{CYAN}"/><stop offset=".5" stop-color="{VIOLET}"/><stop offset="1" stop-color="{MAGENTA}"/></linearGradient>'
               f'<clipPath id="card"><rect x="{X}" y="{Y}" width="{W}" height="{H}" rx="14"/></clipPath>')
    pad = 18 if m else 26
    p.add(f'<rect x="{X}" y="{Y}" width="{W}" height="{H}" rx="14" fill="url(#glass)"/><g clip-path="url(#card)"><rect x="{X}" y="{Y}" width="{W}" height="4" fill="url(#foil)"/>'
          f'<rect x="{X}" y="{Y}" width="110" height="{H}" fill="#fff" opacity=".09" style="animation:sheen 9s ease-in-out infinite;transform:translateX(-200px)"/></g>'
          f'<rect x="{X + .5}" y="{Y + .5}" width="{W - 1}" height="{H - 1}" rx="13.5" fill="none" stroke="{CYAN}" stroke-opacity=".35"/>')
    p.add(text(X + pad, Y + (40 if m else 48), CFG["name"], "display", 24 if m else 30), crest(X + W - pad - 30, Y + 22, 30, "url(#foil)"))
    y = Y + (68 if m else 80)
    for k, v in CFG["pass"]:
        col = 0 if m else 104
        p.add(text(X + pad, y, k, "mono", 11, CYAN))
        if m:
            y += 17
        t, y2 = para(X + pad + col, y, v, W - 2 * pad - col, size=13 if m else 14.5, lead=1.35)
        p.add(t)
        y = y2 + (7 if m else 16)
    since = datetime.date.fromisoformat(DATA["since"])
    foot = Y + H - 18
    bits = "".join(f"{ord(c):08b}" for c in CFG["username"])
    bw = (W - 2 * pad) / len(bits) if m else 1.7
    bars = "".join(f"M{X + pad + i * bw:.1f} {foot - 22}v{22}" for i, b in enumerate(bits) if b == "1")
    if m:
        p.add(f'<path d="{bars}" stroke="{INK}" stroke-opacity=".8" stroke-width="{bw * .8:.2f}"/>')
    else:
        p.add(f'<path d="{bars}" stroke="{INK}" stroke-opacity=".8" stroke-width="1.3"/>',
              text(X + W - pad, foot - 12, "On GitHub since", "mono", 11, MUTE, "end"), text(X + W - pad, foot + 3, since.strftime("%d %b %Y"), "mono", 11, INK, "end"))


# ---------------------------------------------------------------- 2 terminal
def terminal(p):
    m = p.m
    p.shaft()
    size = 12.5 if m else 15.5
    X, Y, W, H = p.x, 14, p.cw, p.h - 40
    p.station(Y + 22, 2)
    p.defs += f'<clipPath id="crt"><rect x="{X}" y="{Y}" width="{W}" height="{H}" rx="10"/></clipPath><linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{CYAN}" stop-opacity="0"/><stop offset="1" stop-color="{CYAN}" stop-opacity=".1"/></linearGradient>'
    p.css += f"@keyframes beam{{from{{transform:translateY(-90px)}}to{{transform:translateY({H + 20}px)}}}}@keyframes cur{{50%{{opacity:0}}}}@keyframes line{{from{{opacity:0;transform:translateX(-10px)}}}}"
    p.add(f'<rect x="{X}" y="{Y}" width="{W}" height="{H}" rx="10" fill="#050816" fill-opacity=".86" stroke="{BLUE}" stroke-opacity=".5"/>'
          f'<path d="M{X} {Y + 44}h{W}" stroke="{BLUE}" stroke-opacity=".35"/><g clip-path="url(#crt)"><rect x="{X}" y="{Y}" width="{W}" height="90" fill="url(#beam)" style="animation:beam 8s linear infinite;transform:translateY(-90px)"/></g>')
    pad = 16 if m else 26
    p.add(text(X + pad, Y + 27, "aman@depth-2", "mono", 12, MUTE), text(X + W - pad, Y + 27, "about.txt", "mono", 12, MUTE, "end"))
    y, n = Y + (74 if m else 80), 0

    def line(s):
        nonlocal n
        n += 1
        return f'<g style="animation:line .5s cubic-bezier(.2,.8,.2,1) {n * .22:.2f}s backwards">{s}</g>'

    def prompt(y, cmd):
        return text(X + pad, y, "$", "mono", size, MAGENTA) + text(X + pad + size * 1.3, y, cmd, "mono", size, CYAN)
    p.add(line(prompt(y, "cat about.txt")))
    y += size * 2
    for l in wrap(CFG["about"], "body", size + 2.5, W - 2 * pad):
        p.add(line(text(X + pad, y, l, "body", size + 2.5, INK)))
        y += (size + 2.5) * 1.5
    y += size * .8
    cmds, cyc = ["open ./stack", "open ./projects", "say hello"], 3.6
    n_c = len(cmds)
    p.add(text(X + pad, y, "$", "mono", size, MAGENTA))
    x0 = X + pad + size * 1.3
    for i, c in enumerate(cmds):
        a, b = 100 * i / n_c, 100 * (i + 1) / n_c
        wid = tw(c, "mono", size)
        pre = "" if i == 0 else f"0%,{a:.2f}%{{transform:scaleX(0)}}"
        p.css += f"@keyframes c{i}{{{pre}{a + .01:.2f}%{{transform:scaleX(0);animation-timing-function:steps({len(c)})}}{a + 12:.2f}%,{b - .02:.2f}%{{transform:scaleX(1)}}{b - .01:.2f}%,100%{{transform:scaleX(0)}}}}"
        p.defs += f'<clipPath id="c{i}"><rect x="{x0:.1f}" y="{y - size - 2:.1f}" width="{wid + size:.1f}" height="{size * 1.6:.1f}" style="transform-origin:{x0:.1f}px 0;{"" if i == 0 else "transform:scaleX(0);"}animation:c{i} {cyc * n_c}s linear infinite"/></clipPath>'
        p.add(f'<g clip-path="url(#c{i})">{text(x0, y, c, "mono", size, CYAN)}<rect x="{x0 + wid + 2:.1f}" y="{y - size:.1f}" width="{size * .55:.1f}" height="{size * 1.2:.1f}" fill="{CYAN}" style="animation:cur 1s steps(1) infinite"/></g>')


# ---------------------------------------------------------------- 3 stack
def stack(p):
    m = p.m
    p.shaft()
    p.heading(44, 3, "Core sample", "Every tool I build with, drilled out in the order it holds the others up.")
    top, bh, X, W = (124, 118, p.x, p.cw) if m else (112, 92, p.x, p.cw)
    tones = [("#17459A", CYAN), ("#1B358F", "#7FB6FF"), ("#2B2A8A", "#A9A1FF"), ("#39237A", "#C59BFF"), ("#4A1F68", "#FF9CCB")]
    p.css += "@keyframes seam{0%{stroke-dashoffset:0}100%{stroke-dashoffset:-100}}@keyframes lift{0%,88%,100%{transform:translateY(0)}94%{transform:translateY(-5px)}}"
    n = len(CFG["strata"])
    p.defs += f'<clipPath id="core"><rect x="{X}" y="{top - 14}" width="{W}" height="{bh * n + 14}" rx="12"/></clipPath>'

    def edge(i, y):
        k = W / 120
        return [(X + W * j / 24, y + (-14 if i == 0 else 5 * math.sin(j * .55 * (1 + i * .13) + i * 2.1) + 3 * math.sin(j * 1.7 + i))) for j in range(25)]
    out = ""
    for i, layer in enumerate(CFG["strata"]):
        base, ink = tones[i]
        y = top + i * bh
        pts = edge(i, y)
        line = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in pts)
        tex = {0: '<path d="M0 12h26" stroke-width=".8"/>', 1: '<path d="M0 6h10M14 18h10" stroke-width="1.1"/>', 2: '<circle cx="6" cy="6" r="1.2"/><circle cx="18" cy="18" r="1.2"/>',
               3: '<path d="M0 24L24 0" stroke-width=".9"/>', 4: '<path d="M0 24L24 0M0 0L24 24" stroke-width=".9"/>'}[i]
        p.defs += (f'<linearGradient id="s{i}"><stop stop-color="{base}" stop-opacity=".95"/><stop offset="1" stop-color="{mix(base, "#0A0B20", .62)}" stop-opacity=".95"/></linearGradient>'
                   f'<pattern id="x{i}" width="24" height="24" patternUnits="userSpaceOnUse"><g stroke="{ink}" fill="{ink if i == 2 else "none"}" opacity=".17">{tex}</g></pattern>')
        shape = line + f"V{top + n * bh + 10}H{X}Z"
        out += f'<path d="{shape}" fill="{ramp(C["depth"], .3)}"/><path d="{shape}" fill="url(#s{i})"/><path d="{shape}" fill="url(#x{i})"/>'
        if i:
            out += (f'<path d="{line}" fill="none" stroke="{ink}" stroke-opacity=".5"/><path d="{line}" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" pathLength="100" stroke-dasharray="8 92" '
                    f'style="animation:seam {7 + i}s linear {-i * 1.6:.1f}s infinite"/>')
    labels = ""
    for i, layer in enumerate(CFG["strata"]):
        ink, y, items = tones[i][1], top + i * bh, layer["items"]
        if m:
            labels += text(X + 14, y + 28, layer["name"], "display", 15) + text(X + W - 14, y + 27, layer["note"], "body", 11.5, ink, "end")
            slot, x0, iy = (W - 20) / 5, X + 10, y + 46
        else:
            labels += text(X + 24, y + 44, layer["name"], "display", 19) + text(X + 24, y + 65, layer["note"], "body", 13, ink)
            slot, x0, iy = 104, X + 210, y + 22
        for j, (ic, label) in enumerate(items):
            cx = x0 + slot * (j + .5)
            sz = 24 if m else 28
            labels += (f'<g style="animation:lift 8s ease-in-out {(i * 5 + j) * .28:.2f}s infinite">{icon(ic, cx - sz / 2, iy, sz, "#fff")}</g>'
                       + text(cx, iy + sz + (17 if m else 20), label, "mono" if "+" in label else "body", 10.8 if m else 13, INK, "middle"))
    p.add(f'<g clip-path="url(#core)">{out}</g>{labels}')
    p.add(f'<rect x="{X + .5}" y="{top - 13.5}" width="{W - 1}" height="{bh * n + 13}" rx="12" fill="none" stroke="#fff" stroke-opacity=".16"/>')


# ---------------------------------------------------------------- 4 telemetry
def months():
    out = {}
    for d, n in DATA["year"]:
        out[d[:7]] = out.get(d[:7], 0) + n
    return list(out.items())[-12:]


def telemetry(p):
    m = p.m
    p.shaft()
    p.heading(44, 4, "Instruments", "Read straight from GitHub. Nothing rounded up.")
    year = sum(n for _, n in DATA["year"])
    cx, cy, R = (p.x + p.cw / 2, 246, 112) if m else (254, 272, 142)
    p.defs += (f'<radialGradient id="dish"><stop stop-color="#0F2A74" stop-opacity=".9"/><stop offset="1" stop-color="#070B20" stop-opacity=".9"/></radialGradient>'
               f'<linearGradient id="sw" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{R * .7:.0f}" y2="{-R * .7:.0f}"><stop stop-color="{CYAN}" stop-opacity=".05"/><stop offset="1" stop-color="{CYAN}" stop-opacity=".4"/></linearGradient>')
    dial = f'<circle r="{R}" fill="url(#dish)" stroke="{BLUE}" stroke-opacity=".7"/>' + "".join(f'<circle r="{R * f:.0f}" fill="none" stroke="{BLUE}" stroke-opacity=".3" stroke-dasharray="2 4"/>' for f in (.55, .77))
    ms = months()
    peak = max(n for _, n in ms) or 1
    r0 = R * .36
    for i, (key, n) in enumerate(ms):
        a0, a1 = math.radians(i * 30 - 90 + 3), math.radians(i * 30 - 90 + 27)
        r = r0 + (R * .94 - r0) * math.sqrt(n / peak) if n else r0 + 2
        pt = lambda rr, a: f"{rr * math.cos(a):.1f} {rr * math.sin(a):.1f}"
        col = mix(BLUE, CYAN, math.sqrt(n / peak))
        dial += f'<path d="M{pt(r0, a0)}L{pt(r, a0)}A{r:.1f} {r:.1f} 0 0 1 {pt(r, a1)}L{pt(r0, a1)}A{r0:.1f} {r0:.1f} 0 0 0 {pt(r0, a0)}Z" fill="{col}" fill-opacity="{.35 + .6 * math.sqrt(n / peak):.2f}"/>'
        am = math.radians(i * 30 - 75)
        dial += text((R + 15) * math.cos(am), (R + 15) * math.sin(am) + 4, calendar.month_abbr[int(key[5:])], "mono", 10, MUTE, "middle")
    e = math.radians(-40)
    dial += f'<g style="animation:spin 9s linear infinite"><path d="M0 0L{R * math.cos(e):.1f} {R * math.sin(e):.1f}A{R} {R} 0 0 1 {R} 0Z" fill="url(#sw)"/><path d="M0 0H{R}" stroke="{CYAN}" stroke-width="1.5"/></g>'
    dial += f'<circle r="{r0 - 3:.0f}" fill="#060A1C" stroke="{CYAN}" stroke-opacity=".6"/>' + text(0, 6, str(year), "display", 25 if m else 31, "#fff", "middle") + text(0, 21 if m else 24, "12 months", "body", 11 if m else 12, MUTE, "middle")
    p.add(f'<g transform="translate({cx} {cy})">{dial}</g>')
    # readouts
    age = (datetime.date.fromisoformat(DATA["year"][-1][0]) - datetime.date.fromisoformat(DATA["since"])).days
    span = (age // 365, "year") if age >= 365 else (age // 30, "month")
    facts = [(DATA["lifetime"], "contributions, all time"), (DATA["active_days"], "days with a contribution"), (DATA["longest_streak"], "day longest streak"),
             (DATA["repos"], "public repositor" + ("y" if DATA["repos"] == 1 else "ies")), (DATA["merged_prs"], "public PRs merged"), 
             (DATA["stars"], "stars earned") if DATA["stars"] >= 10 else (span[0], span[1] + "s" * (span[0] != 1) + " on GitHub")]
    X, Y, cols, rh = (p.x, 420, 2, 66) if m else (452, 126, 2, 74)
    W = p.r - X
    for i, (v, label) in enumerate(facts):
        x, y = X + (i % cols) * W / cols, Y + (i // cols) * rh
        p.add(f'<path d="M{x:.0f} {y}h{W / cols - 18:.0f}" stroke="{BLUE}" stroke-opacity=".45"/><path d="M{x:.0f} {y}h22" stroke="{CYAN}" stroke-width="2.4" style="animation:breathe 4s ease-in-out {-i * .7:.1f}s infinite"/>',
              text(x, y + (30 if m else 36), str(v), "display", 24 if m else 30), text(x, y + (47 if m else 55), label, "body", 12 if m else 13.5, MUTE))
    # languages
    y = Y + 3 * rh + (6 if m else 14)
    total = sum(DATA["languages"].values())
    ls = list(DATA["languages"].items())[:4]
    if total > sum(n for _, n in ls):
        ls.append(("Other", total - sum(n for _, n in ls)))
    cols_ = [CYAN, BLUE, VIOLET, MAGENTA, MUTE]
    p.add(text(X, y + 4, "Public code by size", "mono", 11, MUTE))
    x, y = X, y + 14
    p.defs += f'<clipPath id="lang"><rect x="{X}" y="{y}" width="{W}" height="14" rx="7"/></clipPath>'
    bar = ""
    for (name, n), c in zip(ls, cols_):
        bar += f'<rect x="{x:.1f}" y="{y}" width="{max(0, W * n / total - 1.5):.1f}" height="14" fill="{c}"/>'
        x += W * n / total
    p.css += f"@keyframes run{{from{{transform:translateX(-80px)}}to{{transform:translateX({W + 80:.0f}px)}}}}"
    p.add(f'<g clip-path="url(#lang)">{bar}<rect x="{X}" y="{y}" width="60" height="14" fill="#fff" opacity=".3" style="animation:run 6s linear infinite;transform:translateX(-80px)"/></g>')
    lx, ly = X, y + 34
    for (name, n), c in zip(ls, cols_):
        label = f"{name.replace(' Notebook', '')} {100 * n / total:.0f}%".replace(" 0%", " <1%")
        lw = tw(label, "body", 12.5) + 30
        if lx + lw - 14 > X + W:
            lx, ly = X, ly + 20
        p.add(f'<circle cx="{lx + 4:.1f}" cy="{ly - 4}" r="4" fill="{c}"/>', text(lx + 13, ly, label, "body", 12.5))
        lx += lw


# ---------------------------------------------------------------- 5 drill field
def field_shape(m):
    """Shaft depth per sqrt(contribution), and the panel height needed to show the deepest one."""
    ay, oy, lift, cap = (1.75, 132, 10, 82) if m else (3.1, 122, 16, 144)
    k = min(14 if m else 25, cap / math.sqrt(max(n for _, n in DATA["year"]) or 1))
    low = max([oy + (i // 7 + i % 7 + 2) * ay + lift + k * math.sqrt(n) for i, (_, n) in enumerate(DATA["year"]) if n] or [0])
    return k, max(334 if m else 416, round(low + (66 if m else 84)))


def field(p):
    m = p.m
    p.shaft()
    ds = DATA["year"]
    first = datetime.date.fromisoformat(ds[0][0])
    top_day = max(ds, key=lambda d: d[1])
    p.heading(44, 5, "A year of digging", "Each tile is a day. The more I shipped, the deeper the shaft goes.")
    ax, ay = (5.55, 1.75) if m else (12.2, 3.1)
    ox, oy = p.x + 7 * ax, (132 if m else 122)
    pos = lambda w, d: (ox + (w - d) * ax, oy + (w + d) * ay)
    deep = lambda n: (10 if m else 16) + field_shape(m)[0] * math.sqrt(n)
    p.css += "@keyframes drop{0%{transform:translateY(0);opacity:0}15%{opacity:1}80%{opacity:1}100%{transform:translateY(var(--d));opacity:0}}@keyframes wave{0%,86%,100%{fill-opacity:.2}92%{fill-opacity:.75}}"
    p.defs += (f'<linearGradient id="sl" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{CYAN}" stop-opacity=".95"/><stop offset=".55" stop-color="{BLUE}" stop-opacity=".75"/><stop offset="1" stop-color="{VIOLET}" stop-opacity=".9"/></linearGradient>'
               f'<linearGradient id="sr" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{BLUE}" stop-opacity=".9"/><stop offset=".55" stop-color="#2A3FB8" stop-opacity=".75"/><stop offset="1" stop-color="{MAGENTA}" stop-opacity=".9"/></linearGradient>')
    # the slab of ground the tiles sit on
    W0, D0 = (len(ds) + 6) // 7, 7
    a, b, c, d = pos(0, 0), pos(W0, 0), pos(W0, D0), pos(0, D0)
    lip = 5 if m else 9
    f = lambda q, dy=0: f"{q[0]:.1f} {q[1] + dy:.1f}"
    shafts, tiles = [], ""
    week_of = lambda i: i // 7
    for i, (date, n) in enumerate(ds):
        w, dd = week_of(i), i % 7
        q = [pos(w + u, dd + v) for u, v in ((.08, .08), (.92, .08), (.92, .92), (.08, .92))]
        if n:
            z = deep(n)
            l = f"M{f(q[3])}L{f(q[2])}L{f(q[2], z)}L{f(q[3], z)}Z"
            r = f"M{f(q[2])}L{f(q[1])}L{f(q[1], z)}L{f(q[2], z)}Z"
            mid = pos(w + .5, dd + .5)
            shafts.append((w + dd, f'<path d="{l}" fill="url(#sl)"/><path d="{r}" fill="url(#sr)"/>'
                           f'<ellipse cx="{q[2][0]:.1f}" cy="{q[2][1]:.1f}" rx="{1.3 if m else 2.4}" ry="{3 if m else 6}" fill="#fff" style="--d:{z - 4:.0f}px;animation:drop {2.2 + z / 60:.1f}s ease-in {-(i % 11) * .5:.1f}s infinite"/>'))
            tiles += f'<path d="M{f(q[0])}L{f(q[1])}L{f(q[2])}L{f(q[3])}Z" fill="#E8FDFF" stroke="{CYAN}" stroke-width=".6"/>'
        else:
            tiles += f'<path d="M{f(q[0])}L{f(q[1])}L{f(q[2])}L{f(q[3])}Z" fill="{BLUE}" fill-opacity=".2" style="animation:wave 9s linear {w * .11:.2f}s infinite"/>'
    slab = (f'<path d="M{f(d)}L{f(c)}L{f(c, lip)}L{f(d, lip)}Z" fill="#17358C" fill-opacity=".55"/><path d="M{f(c)}L{f(b)}L{f(b, lip)}L{f(c, lip)}Z" fill="#0E2263" fill-opacity=".7"/>')
    p.add("".join(s for _, s in sorted(shafts, key=lambda s: s[0])), slab,
          f'<path d="M{f(a)}L{f(b)}L{f(c)}L{f(d)}Z" fill="#0A1740" fill-opacity=".62" stroke="{CYAN}" stroke-opacity=".45"/>', tiles)
    # months run along the back edge
    seen = None
    for i in range(0, len(ds), 7):
        mon = ds[i][0][5:7]
        if mon != seen and i // 7 < W0 - 2 and (i or ds[21][0][5:7] == mon):
            q = pos(i / 7, -.7)
            if not m or int(mon) % 2:
                p.add(text(q[0] + (2 if m else 4), q[1] - 3, calendar.month_abbr[int(mon)], "mono", 9.5 if m else 11, MUTE))
        seen = mon
    # call out the deepest day
    i = ds.index(top_day)
    if top_day[1]:
        q = pos(i // 7 + .92, i % 7 + .92)
        y = q[1] + deep(top_day[1])
        when = datetime.date.fromisoformat(top_day[0]).strftime("%d %B").lstrip("0")
        side = -1 if q[0] > p.x + p.cw * .55 else 1  # keep the label inside the panel
        ex, anchor = q[0] + side * (26 if m else 44), "start" if side > 0 else "end"
        p.add(f'<path d="M{q[0]:.0f} {y:.0f}l{side * (10 if m else 16)} 12H{ex:.0f}" fill="none" stroke="{MAGENTA}"/><circle cx="{q[0]:.1f}" cy="{y:.1f}" r="3.2" fill="{MAGENTA}"/>',
              text(ex + side * 7, y + 14, f"Deepest day: {when}", "body", 13 if m else 16, INK, anchor), text(ex + side * 7, y + (30 if m else 34), f"{top_day[1]} contributions", "body", 12 if m else 14, MUTE, anchor))


# ---------------------------------------------------------------- 6 projects
N = len(CFG["projects"])
PROJECT_LINE = "One build worth your time. It opens its repository." if N == 1 else f"{['', '', 'Two', 'Three', 'Four', 'Five', 'Six'][N]} builds worth your time. Each one opens its repository."


def projects_head(p):
    p.shaft()
    p.heading(44, 6, "Brought to the surface", PROJECT_LINE)


def art_cicr(w, h, rnd):
    """Club hierarchy as a live network."""
    cx, cy = w / 2, h / 2
    rings = [(0, 1), (h * .24, 5), (h * .43, 11)]
    nodes = [[(cx + r * 1.35 * math.cos(6.283 * i / n + r), cy + r * math.sin(6.283 * i / n + r)) for i in range(n)] for r, n in rings]
    links = [(nodes[0][0], q) for q in nodes[1]] + [(min(nodes[1], key=lambda a: math.dist(a, q)), q) for q in nodes[2]]
    out = "".join(f'<path d="M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}" stroke="{BLUE}" stroke-opacity=".7"/><path d="M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}" stroke="{CYAN}" stroke-width="2.4" stroke-linecap="round" pathLength="100" stroke-dasharray="12 88" style="animation:flow {2.6 + i % 4 * .7:.1f}s linear {-i * .4:.1f}s infinite"/>' for i, (a, b) in enumerate(links))
    out += "".join(f'<ellipse cx="{cx}" cy="{cy}" rx="{r * 1.35:.0f}" ry="{r:.0f}" fill="none" stroke="{CYAN}" stroke-opacity=".18"/>' for r, _ in rings[1:])
    for lvl, col, r in ((2, BLUE, 5), (1, CYAN, 8), (0, "#fff", 15)):
        out += "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#081033" stroke="{col}" stroke-width="2"/><circle cx="{x:.0f}" cy="{y:.0f}" r="{r * .45:.1f}" fill="{col}" style="animation:breathe {rnd.uniform(2, 5):.1f}s ease-in-out {-rnd.uniform(0, 5):.1f}s infinite"/>' for x, y in nodes[lvl])
    return out


def art_eva(w, h, rnd):
    """A voice orb: speech bars around a listening core."""
    cx, cy, out = w / 2, h / 2, ""
    for i in range(60):
        a = 6.283 * i / 60
        l = h * (.06 + .13 * abs(math.sin(i * .55)) + .05 * rnd.random())
        out += (f'<g transform="translate({cx} {cy}) rotate({math.degrees(a):.0f})"><rect x="{h * .25:.1f}" y="-1.3" width="{l:.1f}" height="2.6" rx="1.3" fill="{mix(CYAN, VIOLET, abs(math.sin(a / 2)))}" '
                f'style="transform-origin:{h * .25:.1f}px 0;animation:talk {rnd.uniform(.9, 1.9):.2f}s ease-in-out {-rnd.uniform(0, 2):.2f}s infinite alternate"/></g>')
    return ('<style>@keyframes talk{from{transform:scaleX(.35)}to{transform:scaleX(1.25)}}</style>'
            f'<radialGradient id="orb" cx=".38" cy=".32"><stop stop-color="#E9FDFF"/><stop offset=".3" stop-color="{CYAN}"/><stop offset=".75" stop-color="{VIOLET}"/><stop offset="1" stop-color="#1B1050"/></radialGradient>{out}'
            f'<circle cx="{cx}" cy="{cy}" r="{h * .19:.0f}" fill="url(#orb)"/><circle class="o" cx="{cx}" cy="{cy}" r="{h * .21:.0f}" fill="none" stroke="{CYAN}" style="animation:ping 3s ease-out infinite"/>'
            + "".join(f'<path d="M{x:.0f} {cy - 26}q{s * 18} 26 0 52" fill="none" stroke="{VIOLET}" stroke-width="2" stroke-linecap="round" opacity=".6" style="animation:breathe 2.4s ease-in-out {k * .3:.1f}s infinite"/>'
                      for s in (-1, 1) for k, x in enumerate(cx + s * (h * (.5 + .11 * k)) for k in range(3))))


def art_mindecho(w, h, rnd):
    """A face as a tracking mesh, echoing outwards."""
    cx, cy, s = w / 2, h / 2, h / 230
    P = {"t": (0, -78), "tl": (-40, -64), "tr": (40, -64), "l": (-58, -20), "r": (58, -20), "jl": (-48, 34), "jr": (48, 34), "cl": (-24, 72), "cr": (24, 72), "c": (0, 82),
         "bl": (-26, -34), "br": (26, -34), "bm": (0, -28), "el1": (-38, -16), "el2": (-14, -14), "el3": (-26, -22), "el4": (-26, -9), "er1": (38, -16), "er2": (14, -14), "er3": (26, -22), "er4": (26, -9),
         "n": (0, 14), "nl": (-10, 20), "nr": (10, 20), "ml": (-22, 42), "mr": (22, 42), "mt": (0, 36), "mb": (0, 52)}
    E = "t-tl t-tr tl-l tr-r l-jl r-jr jl-cl jr-cr cl-c cr-c tl-bl tr-br bl-bm br-bm t-bm t-bl t-br bl-l br-r l-el1 r-er1 el1-el3 el3-el2 el2-el4 el4-el1 er1-er3 er3-er2 er2-er4 er4-er1 bl-el3 br-er3 bm-el2 bm-er2 bm-n el2-n er2-n n-nl n-nr nl-nr el4-nl er4-nr el4-jl er4-jr el1-jl er1-jr jl-ml jr-mr nl-ml nr-mr nl-mt nr-mt ml-mt mt-mr ml-mb mb-mr ml-cl mr-cr mb-c mb-cl mb-cr"
    q = {k: (cx + x * s, cy + y * s) for k, (x, y) in P.items()}
    out = "".join(f'<ellipse class="o" cx="{cx}" cy="{cy}" rx="{74 * s:.0f}" ry="{96 * s:.0f}" fill="none" stroke="{c}" stroke-width="1.5" style="animation:ping 6s ease-out {-i * 1.5:.1f}s infinite"/>' for i, c in enumerate((MAGENTA, VIOLET, CYAN, VIOLET)))
    out += '<path d="' + "".join(f"M{q[a][0]:.1f} {q[a][1]:.1f}L{q[b][0]:.1f} {q[b][1]:.1f}" for a, b in (e.split("-") for e in E.split())) + f'" stroke="{CYAN}" stroke-opacity=".55" stroke-width="1"/>'
    for a, b in (("el", "er"),):
        out += "".join(f'<path d="M{q[k + "1"][0]:.1f} {q[k + "1"][1]:.1f}L{q[k + "3"][0]:.1f} {q[k + "3"][1]:.1f}L{q[k + "2"][0]:.1f} {q[k + "2"][1]:.1f}L{q[k + "4"][0]:.1f} {q[k + "4"][1]:.1f}Z" fill="{CYAN}" fill-opacity=".5" style="animation:breathe 4s ease-in-out infinite"/>' for k in (a, b))
    out += f'<path d="M{q["ml"][0]:.1f} {q["ml"][1]:.1f}L{q["mt"][0]:.1f} {q["mt"][1]:.1f}L{q["mr"][0]:.1f} {q["mr"][1]:.1f}L{q["mb"][0]:.1f} {q["mb"][1]:.1f}Z" fill="{MAGENTA}" fill-opacity=".55"/>'
    return out + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.3" fill="#fff" style="animation:breathe {rnd.uniform(1.5, 4):.1f}s ease-in-out {-rnd.uniform(0, 4):.1f}s infinite"/>' for x, y in q.values())


def art_spectral(w, h, rnd):
    """A broken signal and the curve that bridges it."""
    wave = lambda x: h / 2 + h * .27 * math.sin(x / w * 11) * (.55 + .45 * math.sin(x / w * 4.1 + .6)) + h * .05 * math.sin(x / w * 37)
    g0, g1 = w * .36, w * .66
    pts = [x for x in range(16, int(w) - 15, 3)]
    path = lambda xs, fn=wave: "M" + "L".join(f"{x} {fn(x):.1f}" for x in xs)
    left, right, gap = [x for x in pts if x <= g0], [x for x in pts if x >= g1], [x for x in pts if g0 - 3 <= x <= g1 + 3]
    a, b = gap[0], gap[-1]
    rough = lambda x: wave(a) + (wave(b) - wave(a)) * (3 * ((x - a) / (b - a)) ** 2 - 2 * ((x - a) / (b - a)) ** 3)
    out = "".join(f'<path d="M0 {y:.0f}H{w}" stroke="{BLUE}" stroke-opacity=".22"/>' for y in (h * .2, h * .35, h * .5, h * .65, h * .8))
    out += f'<rect x="{a}" y="{h * .1:.0f}" width="{b - a}" height="{h * .8:.0f}" fill="{MAGENTA}" fill-opacity=".09" stroke="{MAGENTA}" stroke-opacity=".5" stroke-dasharray="3 4"/>'
    out += f'<path d="{path(left)}{path(right)}" fill="none" stroke="{CYAN}" stroke-width="2.6" stroke-linejoin="round"/><path d="{path(gap, rough)}" fill="none" stroke="{VIOLET}" stroke-width="1.8" stroke-dasharray="5 5"/>'
    out += f'<path d="{path(gap)}" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" pathLength="100" stroke-dasharray="100 100" style="animation:mend 7s ease-in-out infinite"/>'
    out += "".join(f'<path d="M{x} {rough(x):.1f}V{wave(x):.1f}" stroke="{MAGENTA}" stroke-width="1.3" opacity=".8"/>' for x in gap[4:-3:4])
    out += "".join(f'<circle cx="{x}" cy="{wave(x):.1f}" r="3" fill="#081033" stroke="{CYAN}" stroke-width="1.6"/>' for x in left[::8] + right[::8])
    return "<style>@keyframes mend{0%,8%{stroke-dashoffset:100}55%,92%{stroke-dashoffset:0}100%{stroke-dashoffset:-100}}</style>" + out


def art_preflight(w, h, rnd):
    """Loose messages on the left, one ordered document on the right."""
    dx, dw, dy, dh = w * .56, w * .33, h * .12, h * .76
    out = ""
    for i in range(7):
        x, y, tilt = w * (.05 + .11 * (i % 3)), h * (.1 + .12 * i), rnd.uniform(-9, 9)
        ty = dy + dh * (.2 + .11 * i)
        d = f"M{x + 46:.0f} {y + 9:.0f}C{w * .46:.0f} {y + 9:.0f} {w * .44:.0f} {ty:.0f} {dx:.0f} {ty:.0f}"
        out += (f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-opacity=".6"/><path d="{d}" fill="none" stroke="{CYAN}" stroke-width="2.4" stroke-linecap="round" pathLength="100" stroke-dasharray="10 90" style="animation:flow {3 + i % 3 * .6:.1f}s linear {-i * .7:.1f}s infinite"/>'
                f'<g transform="rotate({tilt:.0f} {x + 23:.0f} {y + 9:.0f})"><rect x="{x:.0f}" y="{y:.0f}" width="46" height="18" rx="6" fill="#0C1744" stroke="{[CYAN, VIOLET, MAGENTA][i % 3]}" stroke-width="1.4"/><path d="M{x + 8:.0f} {y + 7:.0f}h30M{x + 8:.0f} {y + 12:.0f}h{rnd.randint(10, 24)}" stroke="#fff" stroke-opacity=".65" stroke-width="1.6"/></g>')
    out += f'<rect x="{dx:.0f}" y="{dy:.0f}" width="{dw:.0f}" height="{dh:.0f}" rx="8" fill="#0B1440" stroke="{CYAN}" stroke-width="1.6"/><path d="M{dx + 12:.0f} {dy + dh * .1:.0f}h{dw * .5:.0f}" stroke="#fff" stroke-width="4" stroke-linecap="round"/>'
    for i in range(7):
        y = dy + dh * (.2 + .11 * i)
        out += f'<circle cx="{dx + 14:.0f}" cy="{y:.0f}" r="2.6" fill="{MAGENTA if i == 3 else CYAN}" style="animation:breathe 3s ease-in-out {i * .3:.1f}s infinite"/><path d="M{dx + 24:.0f} {y:.0f}h{(dw - 38) * rnd.uniform(.6, 1):.0f}" stroke="{INK}" stroke-opacity=".6" stroke-width="2.4" stroke-linecap="round"/>'
    return out


ART = {"preflight": art_preflight, "cicr": art_cicr, "eva": art_eva, "mindecho": art_mindecho, "spectral": art_spectral}


def project(p, i, info):
    m, live = p.m, DATA["projects"][info["id"]]
    p.shaft()
    X, Y, W, H = p.x, 8, p.cw, p.h - (8 if info["demo"] else 18) - 8
    aw, ah = (W, 150) if m else (300, H)
    flip = i % 2 and not m
    ax = X + W - aw if flip else X
    r = 14
    p.defs += (f'<clipPath id="cd"><rect x="{X}" y="{Y}" width="{W}" height="{H}" rx="{r}"/></clipPath>'
               f'<linearGradient id="pc" x1="{int(bool(flip))}" y1="0" x2="{1 - int(bool(flip))}" y2="1"><stop stop-color="#16266B" stop-opacity=".95"/><stop offset="1" stop-color="#140E36" stop-opacity=".95"/></linearGradient>'
               f'<radialGradient id="ab"><stop stop-color="{[BLUE, VIOLET, MAGENTA, CYAN][i % 4]}" stop-opacity=".42"/><stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></radialGradient>'
               f'<clipPath id="ac"><rect width="{aw}" height="{ah}"/></clipPath>')
    p.add(f'<path d="M{p.sx + 4} {Y + H / 2:.0f}H{X}" stroke="{CYAN}" stroke-opacity=".6"/><circle cx="{p.sx}" cy="{Y + H / 2:.0f}" r="{4 if m else 5}" fill="#060A18" stroke="{CYAN}" stroke-width="1.6"/>'
          f'<g clip-path="url(#cd)"><rect x="{X}" y="{Y}" width="{W}" height="{H}" fill="url(#pc)"/><g transform="translate({ax} {Y})" clip-path="url(#ac)"><rect width="{aw}" height="{ah}" fill="#060A20" fill-opacity=".72"/>'
          f'<ellipse cx="{aw / 2}" cy="{ah / 2}" rx="{aw * .62:.0f}" ry="{ah * .75:.0f}" fill="url(#ab)"/>{ART[info["id"]](aw, ah, p.rnd)}</g></g>'
          f'<rect x="{X + .5}" y="{Y + .5}" width="{W - 1}" height="{H - 1}" rx="{r - .5}" fill="none" stroke="{CYAN}" stroke-opacity=".32"/>')
    pad = 18 if m else 28
    tx = X + pad if (m or flip) else X + aw + pad
    width = (W if m else W - aw) - 2 * pad
    y = Y + (ah + 34 if m else 46)
    p.add(text(tx, y, info["title"], "display", 21 if m else 27))
    t, y = para(tx, y + (25 if m else 30), info["pitch"], width, size=13.5 if m else 15, fill="#C9D3F2", lead=1.45)
    p.add(t)
    y += 3 if m else 7
    for fact in info["facts"]:
        p.add(f'<path d="M{tx} {y - 4:.0f}h9" stroke="{CYAN}" stroke-width="2"/>', text(tx + 17, y, fact, "body", 13 if m else 14, INK))
        y += 20 if m else 22
    bottom = Y + H - 18
    when = datetime.date.fromisoformat(live["pushed"]).strftime("%b %Y")
    bits = [f"Updated {when}"] + [f"{live[k]} {k[:-1] if live[k] == 1 else k}" for k in ("stars", "forks") if live[k]]
    p.add(text(tx, bottom - 20, info["stack"], "mono", 10.5 if m else 12, CYAN), text(tx, bottom, ", ".join(bits), "body", 12 if m else 13, MUTE),
          text(tx + width, bottom, "View code", "body", 13 if m else 14, "#fff", "end"))
    vw = tw("View code", "body", 13 if m else 14)
    p.add(f'<path d="M{tx + width - vw:.0f} {bottom + 5}h{vw:.0f}" stroke="{CYAN}" stroke-width="1.5"/>')


def demo(p, info):
    p.shaft()
    X, Y, W, H = p.x, 0, p.cw, p.h - 18
    host = info["demo"].split("//")[1]
    s = 12 if p.m else 14
    p.css += f"@keyframes run{{0%,40%{{transform:translateX(-160px) skewX(-20deg)}}100%{{transform:translateX({W + 60}px) skewX(-20deg)}}}}"
    p.defs += f'<clipPath id="b"><rect x="{X}" y="{Y}" width="{W}" height="{H}" rx="12"/></clipPath><linearGradient id="bb"><stop stop-color="{BLUE}"/><stop offset="1" stop-color="{VIOLET}"/></linearGradient>'
    p.add(f'<rect x="{X}" y="{Y}" width="{W}" height="{H}" rx="12" fill="url(#bb)"/><g clip-path="url(#b)"><rect x="{X}" y="0" width="90" height="{H}" fill="#fff" opacity=".22" style="animation:run 5s ease-in-out infinite;transform:translateX(-160px)"/></g>',
          f'<circle cx="{X + 20}" cy="{H / 2}" r="4.5" fill="#fff" style="animation:breathe 2s ease-in-out infinite"/>',
          text(X + 34, H / 2 + s * .36, "Open the live app", "body", s + 1, "#fff"), "" if p.m else text(X + W - 18, H / 2 + s * .36, host, "mono", 12, "#fff", "end"))


# ---------------------------------------------------------------- 7 core
def core(p):
    m, w = p.m, p.w
    cx, cy = w / 2, 196 if m else 200
    p.shaft(bottom=cy)
    p.add(f'<path d="M{p.sx} {cy}H{cx}" stroke="{BLUE}" stroke-width="8" stroke-opacity=".25"/><path d="M{p.sx} {cy}H{cx}" stroke="{CYAN}" stroke-width="2.5" pathLength="100" stroke-dasharray="14 86" style="animation:flow 2.4s linear infinite"/>')
    p.css += "@keyframes beat{0%,100%{transform:scale(.94)}50%{transform:scale(1.05)}}@keyframes ray{0%,100%{opacity:.1}50%{opacity:.5}}"
    p.defs += (f'<radialGradient id="glow"><stop stop-color="{MAGENTA}" stop-opacity=".6"/><stop offset=".35" stop-color="{VIOLET}" stop-opacity=".4"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>'
               f'<radialGradient id="hot"><stop stop-color="#fff"/><stop offset=".3" stop-color="#FFE3F2"/><stop offset=".62" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{VIOLET}" stop-opacity="0"/></radialGradient>')
    R = 150 if m else 190
    p.station(44, 7)
    p.add(text(p.x, 44 + (8 if m else 11), "The core", "display", 22 if m else 30))
    p.add(f'<circle class="o" cx="{cx}" cy="{cy}" r="{R}" fill="url(#glow)" style="animation:beat 5s ease-in-out infinite"/>')
    rays = "".join(f'<path d="M0 0L{R * 1.5 * math.cos(a - .035):.0f} {R * 1.5 * math.sin(a - .035):.0f}L{R * 1.5 * math.cos(a + .035):.0f} {R * 1.5 * math.sin(a + .035):.0f}Z" fill="{MAGENTA}" opacity=".12" style="animation:ray {3 + i % 4}s ease-in-out {-i * .6:.1f}s infinite"/>' for i, a in enumerate(6.283 * i / 14 for i in range(14)))
    p.defs += f'<radialGradient id="fd" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="{R}"><stop stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient><mask id="fm"><circle r="{R}" fill="url(#fd)"/></mask>'
    k = R / 190
    p.add(f'<g transform="translate({cx} {cy})"><g mask="url(#fm)"><g style="animation:spin 90s linear infinite">{rays}</g></g>'
          + "".join(f'<g transform="rotate({t})"><ellipse rx="{118 * k:.0f}" ry="{38 * k:.0f}" fill="none" stroke="{c}" stroke-opacity=".5"/><ellipse rx="{118 * k:.0f}" ry="{38 * k:.0f}" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round" pathLength="100" stroke-dasharray=".01 99.99" style="animation:flow {d}s linear infinite"/></g>'
                    for t, c, d in ((0, CYAN, 5), (60, VIOLET, 7), (120, MAGENTA, 6)))
          + f'<circle class="o" r="{58 * k:.0f}" fill="url(#hot)" style="animation:beat 2.5s ease-in-out infinite"/>{crest(-15 * k, -15 * k, 30 * k, "#2A0F4A")}</g>')
    p.motes(16 if m else 34, 120, p.h, color="#FFB9DA")
    y = p.h - (92 if m else 72)
    if m:
        p.add(text(cx, y, "You made it to the bottom.", "display", 18, INK, "middle"))
        t = wrap("Building something that has to hold up? Come and say hello.", "body", 13.5, p.cw)
        p.add("".join(text(cx, y + 26 + 20 * i, l, "body", 13.5, "#C9D3F2", "middle") for i, l in enumerate(t)))
    else:
        p.add(text(cx, y, "You made it to the bottom.", "display", 30, INK, "middle"), text(cx, y + 34, "Building something that has to hold up? Come and say hello.", "body", 17, "#C9D3F2", "middle"))


def button(p, i, ic, label):
    w = p.w = 100 if p.m else 220
    x, W, H = 5 if p.m else 10, w - (10 if p.m else 20), p.h - 14
    p.add(f'<rect x="{x}" y="6" width="{W}" height="{H}" rx="12" fill="#1A1048" fill-opacity=".9" stroke="{CYAN}" stroke-opacity=".55"/>'
          f'<path d="M{x + 14} 6h{W - 28}" stroke="{CYAN}" stroke-width="2.4" stroke-linecap="round" pathLength="100" stroke-dasharray="30 70" style="animation:flow 4s linear {-i:.0f}s infinite"/>')
    if p.m:
        p.add(icon(ic, w / 2 - 11, 18, 22, "#fff"), text(w / 2, 57, label, "body", 11, INK, "middle"))
    else:
        lw = tw(label, "body", 16)
        x0 = (w - lw - 32) / 2
        p.add(icon(ic, x0, 6 + H / 2 - 11, 22, "#fff"), text(x0 + 32, 6 + H / 2 + 5.5, label, "body", 16, INK))


def base(p):
    s = 11 if p.m else 13
    p.add(text(p.w / 2, 30, "Drawn in Python from live GitHub data. No trackers.", "body", s, MUTE, "middle"))


# ---------------------------------------------------------------- assemble
def sequence():
    """(name, desktop height, mobile height, draw, alt text, link)"""
    year = sum(n for _, n in DATA["year"])
    skills = "; ".join(f'{l["name"]}: {", ".join(n for _, n in l["items"])}' for l in CFG["strata"])
    passes = ". ".join(f"{k}: {v}" for k, v in CFG["pass"])
    seq = [("hero", 474, 540, hero, f'{CFG["name"]}. {CFG["tagline"]} Lately: {", ".join(CFG["lately"])}.', None),
           ("identity", 452, 776, identity, f'Access pass for {CFG["name"]}. {passes}.', None),
           ("terminal", 284, 316, terminal, CFG["about"], None),
           ("stack", 596, 742, stack, f"Technologies I use. {skills}.", None),
           ("telemetry", 462, 706, telemetry, f'GitHub activity: {year} contributions in the last year, {DATA["lifetime"]} in total, {DATA["repos"]} public repositories, longest streak {DATA["longest_streak"]} days.', None),
           ("field", field_shape(False)[1], field_shape(True)[1], field, f"The last 12 months of contributions drawn as shafts drilled into the ground, {year} in total.", None),
           ("projects", 98, 100, projects_head, "Featured projects", None)]
    for i, info in enumerate(CFG["projects"]):
        seq.append((f'project-{info["id"]}', 276 if info["demo"] else 292, 428, lambda p, i=i, info=info: project(p, i, info), f'{info["title"]}: {info["pitch"]} Built with {info["stack"]}. View the code.', "https://github.com/" + info["repo"]))
        if info["demo"]:
            seq.append((f'demo-{info["id"]}', 62, 58, lambda p, info=info: demo(p, info), f'Open the live {info["title"]} app', info["demo"]))
    seq.append(("core", 460, 440, core, "You made it to the bottom. Building something that has to hold up? Come and say hello.", None))
    for i, (ic, label, url) in enumerate(CFG["links"]):
        seq.append((f"link-{ic}", 72, 76, lambda p, i=i, ic=ic, label=label: button(p, i, ic, label), label, url))
    seq.append(("base", 52, 52, base, "Drawn in Python from live GitHub data.", None))
    return seq


def main():
    seq, assets = sequence(), ROOT / "assets"
    assets.mkdir(exist_ok=True)
    keep = set()
    for mobile in (False, True):
        hs = [s[2] if mobile else s[1] for s in seq]
        rows = [0 if s[0].startswith("link-") and i and seq[i - 1][0].startswith("link-") else h for i, (s, h) in enumerate(zip(seq, hs))]
        total, y = sum(rows), 0
        for s, h, row in zip(seq, hs, rows):
            y0 = y if row else y - h
            p = Panel(s[0], h, y0, total, mobile, s[4])
            s[3](p)
            f = assets / f'{s[0]}{"-mobile" if mobile else ""}.svg'
            f.write_text(p.svg())
            keep.add(f.name)
            y += row
    for f in assets.glob("*.svg"):
        if f.name not in keep:
            f.unlink()
    write_readme(seq)


def write_readme(seq):
    pics = ""
    for name, _, _, _, alt, link in seq:
        width = "25%" if name.startswith("link-") else "100%"
        pic = (f'<picture><source media="(max-width: 600px)" srcset="assets/{name}-mobile.svg">'
               f'<img src="assets/{name}.svg" width="{width}" align="top" alt="{escape(alt)}"></picture>')
        pics += f'<a href="{escape(link)}">{pic}</a>' if link else pic
    lines = [f'<p align="center">{pics}</p>', "", "<details>", "<summary>Read this page as plain text</summary>", "", f'**{CFG["name"]}.** {CFG["tagline"]}', "", CFG["about"], ""]
    lines += [f"- **{k}:** {v}" for k, v in CFG["pass"]] + ["", "**Tools**", ""]
    lines += [f'- **{l["name"]}:** {", ".join(n for _, n in l["items"])}' for l in CFG["strata"]] + ["", "**Projects**", ""]
    for i in CFG["projects"]:
        lines.append(f'- [{i["title"]}](https://github.com/{i["repo"]}): {i["pitch"]}' + (f' [Live app]({i["demo"]})' if i["demo"] else ""))
    lines += ["", "**Find me:** " + ", ".join(f"[{l}]({u})" for _, l, u in CFG["links"]), "", "</details>", ""]
    (ROOT / "README.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()
    print(f'{len(list((ROOT / "assets").glob("*.svg")))} files, {sum(f.stat().st_size for f in (ROOT / "assets").glob("*.svg")) // 1024} KB')
