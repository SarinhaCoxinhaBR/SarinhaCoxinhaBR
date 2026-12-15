"""Build the animated profile images in ../assets.

Design: a terminal lit by violet LED dots. Every section is a command, the name and the
monograms are drawn as LED matrices, and everything moves in slow waves, like water.
Numbers come from the GitHub API (run by the GitHub Action every morning), so they are real.

To change a text, edit it below and push: the GitHub Action rebuilds the images.
Run locally:  pip install uharfbuzz fonttools pillow  then  python .profile/build.py
"""
import datetime
import json
import math
import os
import urllib.request

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
OUT = os.path.join(HERE, "..", "assets")
DATA = os.path.join(HERE, "data.json")
USER = "SarinhaCoxinhaBR"

# ------------------------------------------------------------------- colours
BG = "#07060A"
PANEL = "#0D0B13"
EDGE = "#221C2F"
OFF = "#19141F"                     # an LED that is off
V = ["#2B2140", "#3E2D66", "#5A3FA0", "#7B5CE6", "#A38BFF", "#D9CEFF"]  # violet LED levels
TXT, TXT2, TXT3 = "#ECE8F5", "#A39CB5", "#6B6479"
GREYS = ["#6B6479", "#3E3849"]
WATER = "cubic-bezier(.37,0,.63,1)"   # sine in-out, for waves
OUTE = "cubic-bezier(.16,1,.3,1)"     # soft ease-out, for entrances

# ------------------------------------------------------------------- content
PROFILE = dict(
    name="SARAH",
    role="Full-stack developer in training",
    lines=["Informatiker EFZ, application development",
           "German, English, Portuguese",
           "Java, Spring Boot, React, React Native, Docker"],
)

PROJECTS = [
    dict(repo="SarinhaCoxinhaBR/it3b-m321", status="in progress", meta="M321, class project",
         log="building Relay, chat services on RabbitMQ",
         desc="Relay, a distributed chat. Services talk over RabbitMQ, a batch writer saves 500 "
              "messages per transaction and clients get updates over SSE.",
         tags=["Spring Boot", "RabbitMQ", "PostgreSQL", "Docker"]),
    dict(repo="StephanieHartmann/Cleaning_Service", meta="team project",
         log="Service Auftrag: legacy PHP to Next.js",
         desc="Service Auftrag: order management moved from legacy PHP to Next.js and a PHP API, "
              "from capture to a signed A4 sheet.",
         tags=["Next.js", "TypeScript", "PHP", "Supabase"]),
    dict(repo="StephanieHartmann/bidrush", meta="M223, team of two",
         log="BidRush: real-time auctions in Spring Boot",
         desc="Live auction platform. JWT login, real-time bids over STOMP and optimistic "
              "locking, so no bid gets lost.",
         tags=["Spring Boot", "Spring Security", "WebSocket", "H2"]),
    dict(repo="StephanieHartmann/vibecheckApp", meta="M335, team of two",
         log="VibeCheck: React Native app with camera and GPS",
         desc="VibeCheck: share a mood with a photo, your place and a Jamendo song. Comments, "
              "search and push notifications.",
         tags=["React Native", "Expo", "Firebase"]),
    dict(repo="StephanieHartmann/onlinecourses", meta="team project",
         log="Online Courses: REST API with Spring Boot and JPA",
         desc="REST API for courses and lessons with full CRUD, one-to-many with cascade delete, "
              "H2 and a Postman collection.",
         tags=["Spring Boot", "JPA", "H2", "Postman"]),
    dict(repo="StephanieHartmann/LostOnTheIslandGame", meta="team project",
         log="Lost on the Island: a Java text adventure",
         desc="Text adventure in the terminal. Rooms, items and animals are classes, and you "
              "type commands to survive the island.",
         tags=["Java", "Maven", "OOP"]),
]

STACK = [("Jv", "Java"), ("Sb", "Spring Boot"), ("Js", "JavaScript"), ("Ts", "TypeScript"),
         ("Re", "React"), ("Nx", "Next.js"), ("Rn", "React Native"), ("Php", "PHP"),
         ("Py", "Python"), ("Sql", "SQL"), ("Pg", "PostgreSQL"), ("My", "MySQL"),
         ("Dk", "Docker"), ("Mq", "RabbitMQ"), ("Fb", "Firebase"), ("Git", "Git")]


# ------------------------------------------------------------------- data from GitHub
def api(url, token, body=None):
    request = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                     headers={"Accept": "application/vnd.github+json"})
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def fetch():
    """Read the cache, refresh it from the GitHub API where possible, save it again."""
    data = {"repos": {}}
    if os.path.exists(DATA):
        with open(DATA) as f:
            data = json.load(f)
    token = os.environ.get("GITHUB_TOKEN")
    if token:  # the GraphQL API needs a token; the Action provides one
        query = """query($login:String!){user(login:$login){
          repositories(privacy:PUBLIC, ownerAffiliations:OWNER){totalCount}
          contributionsCollection{totalCommitContributions totalRepositoriesWithContributedCommits
            contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
        try:
            user = api("https://api.github.com/graphql", token, {"query": query, "variables": {"login": USER}})["data"]["user"]
            cc = user["contributionsCollection"]
            data["calendar"] = [[d["date"], d["contributionCount"]]
                                for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
            data["totals"] = {"contributions": cc["contributionCalendar"]["totalContributions"],
                              "commits": cc["totalCommitContributions"],
                              "repos_contributed": cc["totalRepositoriesWithContributedCommits"],
                              "public_repos": user["repositories"]["totalCount"]}
        except Exception as error:
            print("GraphQL not reachable, keeping saved values:", error)
    for p in PROJECTS:
        repo = data["repos"].setdefault(p["repo"], {})
        try:
            repo["languages"] = api(f'https://api.github.com/repos/{p["repo"]}/languages', token)
            last = api(f'https://api.github.com/repos/{p["repo"]}/commits?per_page=1', token)[0]
            repo["sha"] = last["sha"][:7]
            repo["date"] = last["commit"]["committer"]["date"][:10]
        except Exception as error:
            print(f'{p["repo"]}: API not reachable, keeping saved values ({error})')
    with open(DATA, "w") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    return data


def streaks(calendar):
    days = [c for _, c in calendar]
    longest = run = 0
    for c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    tail = days[:-1] if days and days[-1] == 0 else days  # today may still be empty
    for c in reversed(tail):
        if not c:
            break
        current += 1
    return current, longest, sum(1 for c in days if c)


# ------------------------------------------------------------------- type
class Face:
    def __init__(self, file, key, **variations):
        face = hb.Face(hb.Blob.from_file_path(os.path.join(FONTS, file)))
        self.font = hb.Font(face)
        self.font.set_variations(variations)
        self.upm = face.upem
        self.key = key

    def shape(self, text):
        if not text:
            return []
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"kern": True})
        return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def width(self, text, size):
        return sum(a for _, a, _, _ in self.shape(text)) * size / self.upm

    def outline(self, gid):
        pen = SVGPathPen(None, ntos=lambda v: f"{v:.0f}")
        self.font.draw_glyph_with_pen(gid, TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        return pen.getCommands()


MONO = Face("JetBrainsMono.ttf", "m", wght=400)
MONO6 = Face("JetBrainsMono.ttf", "n", wght=620)
MONO8 = Face("JetBrainsMono.ttf", "o", wght=800)


def led_cells(text, rows, font="SchibstedGrotesk.ttf", weight=820, gap=1):
    """Rasterise text into LED cells (col, row), the way a dot-matrix display would show it."""
    s = 24
    f = ImageFont.truetype(os.path.join(FONTS, font), int(rows * s / 0.72))
    f.set_variation_by_axes([weight])
    top = min(f.getbbox(ch)[1] for ch in text if ch.strip())
    bottom = max(f.getbbox(ch)[3] for ch in text if ch.strip())
    cells, col0 = [], 0
    for ch in text:
        x0, _, x1, _ = f.getbbox(ch)
        img = Image.new("L", (x1 - x0 + 2 * s, bottom - top + 2 * s), 0)
        ImageDraw.Draw(img).text((s - x0, s - top), ch, font=f, fill=255)
        lit = []
        for r in range(img.height // s):
            for c in range(img.width // s):
                box = img.crop((c * s, r * s, c * s + s, r * s + s))
                if box.resize((1, 1), Image.BOX).getpixel((0, 0)) > 105:
                    lit.append((c, r))
        if lit:
            minc = min(c for c, _ in lit)
            cells += [(col0 + c - minc, r - 1) for c, r in lit]   # row 0 of the image is margin
            col0 += max(c for c, _ in lit) - minc + 1 + gap
    return cells


class Svg:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.glyphs, self.defs, self.css, self.parts = {}, [], [], []
        self.n = 0

    def uid(self, prefix="u"):
        self.n += 1
        return f"{prefix}{self.n}"

    def add(self, s):
        self.parts.append(s)

    def tstr(self, face, txt, x, y, size, fill, anchor="start"):
        w = face.width(txt, size)
        if anchor == "end":
            x -= w
        elif anchor == "middle":
            x -= w / 2
        s = size / face.upm
        uses = []
        for gid, adv, xo, yo in face.shape(txt):
            key = f"{face.key}{gid}"
            if key not in self.glyphs:
                self.glyphs[key] = face.outline(gid)
            if self.glyphs[key]:
                uses.append(f'<use href="#{key}" x="{(x + xo * s) / s:.1f}" y="{(y - yo * s) / s:.1f}"/>')
            x += adv * s
        return f'<g fill="{fill}" transform="scale({s:.5f})">{"".join(uses)}</g>'

    def text(self, face, txt, x, y, size, fill, anchor="start"):
        self.add(self.tstr(face, txt, x, y, size, fill, anchor))
        return face.width(txt, size)

    def wrap(self, face, txt, size, width):
        lines, cur = [], ""
        for word in txt.split():
            trial = f"{cur} {word}".strip()
            if face.width(trial, size) <= width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        return lines + [cur]

    def keyframes(self, body):
        name = self.uid("k")
        self.css.append(f"@keyframes {name}{{{body}}}")
        return name

    def save(self, name):
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items() if d)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{self.label}">'
               f'<title>{self.label}</title><style>{BASE_CSS}{"".join(self.css)}</style>'
               f'<defs>{glyphs}{COMMON_DEFS}{"".join(self.defs)}</defs>{"".join(self.parts)}</svg>')
        with open(os.path.join(OUT, name), "w") as f:
            f.write(svg)
        return len(svg)


BASE_CSS = (
    f".in{{animation:in 1.2s {OUTE} both}}@keyframes in{{from{{opacity:0;transform:translateY(18px)}}}}"
    f".on{{animation:on .7s {OUTE} both}}@keyframes on{{from{{opacity:0}}}}"
    f".shim{{animation:shim 4.8s {WATER} infinite}}@keyframes shim{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}"
    f".pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 2.6s {OUTE} infinite}}"
    "@keyframes pulse{0%{transform:scale(1);opacity:.7}75%,100%{transform:scale(3);opacity:0}}"
    "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
    + "".join(f".l{int(p * 10)}{{animation:on .7s {OUTE} both,shim {p}s {WATER} infinite}}" for p in (4.2, 4.4, 4.8, 5.2, 6.0))
    + "@media (prefers-reduced-motion:reduce){*{animation:none!important}.pulse{opacity:0}}"
)

COMMON_DEFS = (
    f'<radialGradient id="vglow"><stop offset="0" stop-color="{V[3]}" stop-opacity=".35"/>'
    f'<stop offset="1" stop-color="{V[3]}" stop-opacity="0"/></radialGradient>'
    '<filter id="grain" x="0" y="0" width="100%" height="100%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>'
    '<feColorMatrix type="saturate" values="0"/></filter>'
)


# ------------------------------------------------------------------- shared parts
W = 1200


def panel(svg, h, w=W, r=22):
    svg.add(f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="{BG}" stroke="{EDGE}" stroke-width="1.5"/>'
            f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" filter="url(#grain)" opacity=".05"/>')


def heading(svg, x, y, word, command, right=None):
    svg.add(f'<g class="in"><rect x="{x}" y="{y - 13}" width="13" height="13" rx="2" fill="{V[4]}"/>')
    w = svg.text(MONO8, word, x + 24, y, 21, TXT)
    svg.text(MONO, command, x + 24 + w + 16, y, 15, TXT3)
    if right:
        svg.text(MONO8, right, W - 60, y, 21, V[4], anchor="end")
    svg.add('</g>')


LED_PERIODS = (4.2, 4.4, 4.8, 5.2, 6.0)


def led_attr(enter, wave, period=4.8):
    """An LED switches on at `enter`, then breathes with a slow wave that starts `wave` seconds later."""
    return f'class="l{int(period * 10)}" style="animation-delay:{enter:.2f}s,{enter + .8 + wave:.2f}s"'


def led_matrix(svg, cells, x, y, pitch, size, color, enter=0.0, sweep=0.02, shimmer=0.045, period=4.8, breathe=True):
    """Draw LED cells that switch on from left to right; a shimmer wave then keeps flowing over them."""
    out = []
    for c, r in cells:
        d1 = enter + c * sweep
        attr = led_attr(d1, c * shimmer + (20 - r) * shimmer * .6, period) if breathe else f'class="on" style="animation-delay:{d1:.2f}s"'
        out.append(f'<rect x="{x + c * pitch:.1f}" y="{y + r * pitch:.1f}" width="{size}" height="{size}" rx="{size * .2:.1f}" '
                   f'fill="{color}" {attr}/>')
    svg.add("".join(out))


def lang_colors(names):
    ramp = [V[5], V[4], V[3], V[2]] + GREYS
    return {n: ramp[min(i, len(ramp) - 1)] for i, n in enumerate(names)}


def shares_of(lang, keep, min_share=0.0):
    total = sum(lang.values())
    top = sorted(lang.items(), key=lambda kv: -kv[1])
    named = top[:keep]
    other = total - sum(v for _, v in named)
    shares = [(k, v / total) for k, v in named]
    if other > total * min_share and other > 0:
        shares.append(("Other", other / total))
    return shares


# ------------------------------------------------------------------- hero
def hero():
    H = 520
    svg = Svg(W, H, f'Sarah. {PROFILE["role"]}. ' + ". ".join(PROFILE["lines"]) + ".")
    panel(svg, H)
    svg.add('<g class="in">')
    svg.text(MONO, "~ $ whoami", 60, 58, 14, TXT3)
    svg.text(MONO, USER, W - 60, 58, 14, TXT3, anchor="end")
    svg.add('</g>')

    # a pond of LEDs: rings of light travel outwards, like a drop falling into water
    cx, cy, pitch, rad = 270, 286, 14, 13
    svg.add(f'<ellipse cx="{cx}" cy="{cy}" rx="230" ry="230" fill="url(#vglow)"/>')
    ripple = svg.keyframes("0%,100%{opacity:.1;transform:scale(.65)}50%{opacity:1;transform:scale(1)}")
    svg.css.append(f".rp{{transform-box:fill-box;transform-origin:center;animation:{ripple} 3.4s {WATER} infinite both}}")
    dots = []
    for i in range(-rad, rad + 1):
        for j in range(-rad, rad + 1):
            d = math.hypot(i, j)
            if d > rad + .2:
                continue
            color = V[5] if d < 4 else V[4] if d < 9 else V[3]
            dots.append(f'<circle class="rp" cx="{cx + i * pitch}" cy="{cy + j * pitch}" r="4.3" fill="{color}" '
                        f'style="animation-delay:{d * .16:.2f}s"/>')
    svg.add(f'<g class="on" style="animation-duration:1.6s">{"".join(dots)}</g>')

    # the name as a dot-matrix sign
    cells = led_cells(PROFILE["name"], 13)
    pitch = min(10, (W - 60 - 560) / (max(c for c, _ in cells) + 1))   # the sign always fits the panel
    led_matrix(svg, cells, 560, 112, round(pitch, 2), round(pitch * .8, 2), V[4], enter=.3)
    svg.add('<g class="in" style="animation-delay:.9s">')
    svg.text(MONO6, PROFILE["role"], 560, 300, 24, TXT)
    for k, line in enumerate(PROFILE["lines"]):
        y = 346 + k * 34
        svg.add(f'<rect x="560" y="{y - 11}" width="10" height="10" rx="2" fill="{V[3]}"/>')
        svg.text(MONO, line, 584, y, 16, TXT2)
    svg.add('</g>')
    svg.add('<g class="in" style="animation-delay:1.3s">')
    svg.text(MONO6, "$", 560, 470, 16, V[4])
    svg.add(f'<rect x="580" y="456" width="10" height="18" fill="{TXT}" style="animation:blink 1.1s steps(1) infinite"/></g>')
    return svg.save("hero.svg")


# ------------------------------------------------------------------- about: git log --graph
def about(data):
    rows = []
    for p in PROJECTS:
        info = data["repos"].get(p["repo"], {})
        rows.append((info.get("date", ""), info.get("sha", "·······"), p["log"]))
    rows.sort(key=lambda r: r[0], reverse=True)
    H = 140 + len(rows) * 52
    svg = Svg(W, H, "About, as a git log: " + ". ".join(r[2] for r in rows) + ".")
    panel(svg, H)
    heading(svg, 60, 70, "about", "git log --graph")
    gx, y0 = 92, 128
    y1 = y0 + (len(rows) - 1) * 52
    grow = svg.keyframes("from{transform:scaleY(0)}")
    svg.add(f'<line x1="{gx}" y1="{y0}" x2="{gx}" y2="{y1}" stroke="{V[2]}" stroke-width="2" '
            f'style="transform-box:fill-box;transform-origin:center top;animation:{grow} 1.6s {OUTE} .2s both"/>')
    # a drop of light keeps flowing down the branch
    flow = svg.keyframes(f"0%{{transform:translateY(0);opacity:0}}12%{{opacity:1}}88%{{opacity:1}}100%{{transform:translateY({y1 - y0}px);opacity:0}}")
    svg.add(f'<g style="animation:{flow} 3.6s {WATER} 1.8s infinite both"><circle cx="{gx}" cy="{y0}" r="9" fill="{V[4]}" opacity=".35"/>'
            f'<circle cx="{gx}" cy="{y0}" r="3.5" fill="{V[5]}"/></g>')
    slide = svg.keyframes("from{opacity:0;transform:translateX(-14px)}")
    for i, (date, sha, msg) in enumerate(rows):
        y = y0 + i * 52
        svg.add(f'<g style="animation:{slide} .9s {OUTE} {.3 + i * .14:.2f}s both">')
        if i == 0:
            svg.add(f'<rect class="pulse" x="{gx - 7}" y="{y - 7}" width="14" height="14" rx="3" fill="{V[4]}"/>'
                    f'<rect x="{gx - 7}" y="{y - 7}" width="14" height="14" rx="3" fill="{BG}" stroke="{V[5]}" stroke-width="2"/>')
        else:
            svg.add(f'<rect x="{gx - 6}" y="{y - 6}" width="12" height="12" rx="2.5" fill="{V[3]}"/>')
        x = 124
        x += svg.text(MONO6, sha, x, y + 6, 16, V[4]) + 14
        if i == 0:
            x += svg.text(MONO6, "(HEAD -> main)", x, y + 6, 15, V[5]) + 14
        svg.text(MONO, msg, x, y + 6, 16, TXT if i == 0 else TXT2)
        if date:
            svg.text(MONO, datetime.date.fromisoformat(date).strftime("%b %Y"), W - 60, y + 6, 14, TXT3, anchor="end")
        svg.add('</g>')
    return svg.save("about.svg")


# ------------------------------------------------------------------- stack
def stack():
    cols, rows_n, gap = 8, 2, 14
    tw = (W - 120 - (cols - 1) * gap) / cols
    th = 122
    H = 112 + rows_n * th + (rows_n - 1) * gap + 48
    svg = Svg(W, H, "Stack: " + ", ".join(n for _, n in STACK) + ".")
    panel(svg, H)
    heading(svg, 60, 70, "stack", "ls ~/stack | wc -l", right=str(len(STACK)))
    for k, (mono, name) in enumerate(STACK):
        c, r = k % cols, k // cols
        x, y = 60 + c * (tw + gap), 112 + r * (th + gap)
        d = .2 + (c + r) * .07
        svg.add(f'<g class="in" style="animation-delay:{d:.2f}s">')
        svg.add(f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{th}" rx="14" fill="{PANEL}" stroke="{EDGE}"/>')
        cells = led_cells(mono, 7, weight=760)
        width = (max(cc for cc, _ in cells) + 1) * 6
        # one breathing wave per tile, offset along the wall, so light rolls across all tiles
        svg.add(f'<g style="animation:shim 4.8s {WATER} {1.5 + (c + r * .5) * .3:.2f}s infinite">')
        led_matrix(svg, cells, x + (tw - width) / 2, y + 26, 6, 4.8, V[4], enter=d + .2, sweep=.015, breathe=False)
        svg.add('</g>')
        svg.text(MONO, name, x + tw / 2, y + th - 22, 13, TXT2, anchor="middle")
        svg.add('</g>')
    return svg.save("stack.svg")


# ------------------------------------------------------------------- stats and languages
def stats(data):
    H = 540
    totals, cal = data.get("totals"), data.get("calendar")
    lang = {}
    for p in PROJECTS:
        for k, v in data["repos"].get(p["repo"], {}).get("languages", {}).items():
            lang[k] = lang.get(k, 0) + v
    svg = Svg(W, H, "Stats from the GitHub API.")
    panel(svg, H)
    heading(svg, 60, 70, "stats", f"gh api users/{USER}")

    base, row_h, max_rows, bw = 450, 12, 24, 66
    if totals and cal:
        current, longest, active = streaks(cal)
        bars = [("contributions", totals["contributions"]), ("commits", totals["commits"]),
                ("active days", active), ("best streak", longest), ("repos", totals["repos_contributed"])]
        peak = max(v for _, v in bars) or 1
        svg.label = "Stats from the GitHub API, last 12 months: " + ", ".join(f"{v} {k}" for k, v in bars) + "."
        for b, (name, value) in enumerate(bars):
            x = 60 + b * 114
            n = max(1, round(max_rows * value / peak)) if value else 0
            rects = []
            for r in range(n):
                y = base - (r + 1) * row_h
                color = V[5] if r == n - 1 else V[4] if r >= n - 3 else V[3]
                rects.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{row_h - 3}" rx="2" fill="{color}" '
                             f'{led_attr(.3 + b * .12 + r * .035, b * .35 + r * .06, 4.2)}/>')
            svg.add("".join(rects))
            svg.add(f'<g class="in" style="animation-delay:{.4 + b * .12 + n * .035:.2f}s">')
            svg.text(MONO8, f"{value:,}".replace(",", "'"), x, base - n * row_h - 14, 22, TXT)
            svg.add('</g>')
            svg.text(MONO, name, x, base + 30, 13, TXT2)
    else:
        svg.text(MONO, "syncing with GitHub, the next run of the Action fills this in", 60, 260, 15, TXT3)

    # languages as a 10 x 10 grid of LEDs
    hx = 680
    svg.add(f'<g class="in"><rect x="{hx}" y="57" width="13" height="13" rx="2" fill="{V[4]}"/>')
    w = svg.text(MONO8, "languages", hx + 24, 70, 21, TXT)
    svg.text(MONO, f"across {len(PROJECTS)} projects", hx + 24 + w + 16, 70, 15, TXT3)
    svg.add('</g>')
    if sum(lang.values()):
        shares = shares_of(lang, 5)
        colors = lang_colors([k for k, _ in shares])
        counts = [round(s * 100) for _, s in shares]
        counts[0] += 100 - sum(counts)
        seq = [k for (k, _), n in zip(shares, counts) for _ in range(n)]
        pitch, size, gx, gy = 26, 21, hx, 116
        svg.add("".join(f'<rect x="{gx + (i % 10) * pitch}" y="{gy + (i // 10) * pitch}" width="{size}" height="{size}" rx="3.5" '
                        f'fill="{colors[k]}" {led_attr(.3 + (i % 10 + i // 10) * .035, (i % 10 + i // 10) * .09, 5.2)}/>'
                        for i, k in enumerate(seq)))
        lx = gx + 10 * pitch + 28
        for i, (k, s) in enumerate(shares):
            y = gy + 18 + i * 34
            svg.add(f'<g class="in" style="animation-delay:{.5 + i * .08:.2f}s"><rect x="{lx}" y="{y - 12}" width="12" height="12" rx="2.5" fill="{colors[k]}"/>')
            svg.text(MONO6, k, lx + 22, y, 15, TXT)
            svg.text(MONO, f"{s * 100:.1f}%", W - 60, y, 14, TXT2, anchor="end")
            svg.add('</g>')
        svg.label += " Languages across the projects: " + ", ".join(f"{k} {s * 100:.0f}%" for k, s in shares) + "."
    return svg.save("stats.svg")


# ------------------------------------------------------------------- contribution streak
def streak(data):
    H = 400
    cal = data.get("calendar")
    svg = Svg(W, H, "Contribution calendar of the last 12 months.")
    panel(svg, H)
    heading(svg, 60, 70, "streak", 'git log --since="1 year ago"')
    if not cal:
        svg.text(MONO, "syncing with GitHub, the next run of the Action fills this in", 60, 200, 15, TXT3)
        return svg.save("streak.svg")
    first = datetime.date.fromisoformat(cal[0][0])
    cells = [None] * ((first.weekday() + 1) % 7) + cal   # GitHub weeks start on Sunday
    weeks = math.ceil(len(cells) / 7)
    pitch, size, x0, y0 = 17.5, 13.5, 118, 132
    nonzero = sorted(c for _, c in cal if c)
    q = [nonzero[int(len(nonzero) * f)] if nonzero else 1 for f in (.25, .5, .75)]

    def level(c):
        if not c:
            return OFF
        return V[2] if c <= q[0] else V[3] if c <= q[1] else V[4] if c <= q[2] else V[5]

    for label, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        svg.text(MONO, label, 60, y0 + row * pitch + 11, 12, TXT3)
    last_month, columns = None, []
    for w in range(weeks):
        col = cells[w * 7:(w + 1) * 7]
        days = [item for item in col if item]
        if days and days[0][0][:7] != last_month and w < weeks - 2:
            svg.text(MONO, datetime.date.fromisoformat(days[0][0]).strftime("%b"), x0 + w * pitch, y0 - 14, 12, TXT3)
            last_month = days[0][0][:7]
        rects = "".join(f'<rect x="{x0 + w * pitch:.1f}" y="{y0 + d * pitch:.1f}" width="{size}" height="{size}" rx="3" '
                        f'fill="{level(item[1])}"/>' for d, item in enumerate(col) if item)
        # every week is one column; a wave of light rolls through the columns, left to right
        columns.append(f'<g {led_attr(.2 + w * .018, w * .09, 6)}>{rects}</g>')
    svg.add("".join(columns))
    current, longest, _ = streaks(cal)
    total = data.get("totals", {}).get("contributions", sum(c for _, c in cal))
    def days(n):
        return f"{n} day" if n == 1 else f"{n} days"

    facts = [(f"{total:,}".replace(",", "'"), "contributions in 12 months"), (days(current), "current streak"),
             (days(longest), "longest streak")]
    svg.label = (f"Contribution calendar of the last 12 months: {total} contributions, "
                 f"current streak {current} days, longest streak {longest} days.")
    for i, (big, small) in enumerate(facts):
        svg.add(f'<g class="in" style="animation-delay:{1.2 + i * .12:.2f}s">')
        svg.text(MONO8, big, 118 + i * 300, 336, 26, V[5])
        svg.text(MONO, small, 118 + i * 300, 362, 13, TXT2)
        svg.add('</g>')
    return svg.save("streak.svg")


# ------------------------------------------------------------------- projects
def projects_heading():
    svg = Svg(W, 108, "Projects, pinned.")
    panel(svg, 108)
    heading(svg, 60, 64, "projects", "gh repo list --pinned", right=str(len(PROJECTS)))
    return svg.save("projects.svg")


def card_file(p):
    return f'project-{p["repo"].split("/")[1].lower()}.svg'


def project_card(p, data, index):
    CW, CH = 600, 320
    owner, name = p["repo"].split("/")
    lang = data["repos"].get(p["repo"], {}).get("languages", {})
    svg = Svg(CW, CH, f'{name}. {p["desc"]} {", ".join(p["tags"])}.')
    panel(svg, CH, w=CW, r=20)
    svg.add(f'<g class="in" style="animation-delay:{.1 + (index % 2) * .12:.2f}s">')
    for c, r in [(0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)]:   # a tiny LED repo glyph
        svg.add(f'<rect x="{34 + c * 5.5}" y="{46 + r * 5.5}" width="4.2" height="4.2" rx="1" fill="{V[4]}"/>')
    nw = svg.text(MONO8, name, 62, 62, 21, V[5])
    pw = MONO.width("Public", 12) + 18
    svg.add(f'<rect x="{62 + nw + 14:.1f}" y="45" width="{pw:.1f}" height="22" rx="11" fill="none" stroke="{EDGE}" stroke-width="1.2"/>')
    svg.text(MONO, "Public", 62 + nw + 14 + 9, 60.5, 12, TXT2)
    if p.get("status"):
        tw = MONO.width(p["status"], 12.5)
        dx = CW - 40 - tw - 14
        svg.add(f'<circle class="pulse" cx="{dx:.1f}" cy="56" r="4" fill="{V[5]}"/><circle cx="{dx:.1f}" cy="56" r="4" fill="{V[5]}"/>')
        svg.text(MONO, p["status"], CW - 40, 60.5, 12.5, V[5], anchor="end")
    svg.text(MONO, f'{owner}/{name}, {p["meta"]}', 34, 92, 12.5, TXT3)
    for i, line in enumerate(svg.wrap(MONO, p["desc"], 15, CW - 68)[:3]):
        svg.text(MONO, line, 34, 132 + i * 23, 15, TXT2)
    x = 34
    for i, tag in enumerate(p["tags"]):
        if i == 0:
            svg.add(f'<circle cx="{x + 5}" cy="214" r="5" fill="{V[4]}"/>')
            x += 16
        x += svg.text(MONO6, tag, x, 219, 13, TXT if i == 0 else TXT2) + 18
    svg.add('</g>')

    # language bar: LEDs fill up like water, then a slow wave keeps flowing through them
    n_cells, pitch, size, bx, by = 48, 11.2, 8.6, 34, 246
    if sum(lang.values()):
        shares = shares_of(lang, 3, .005)
        colors = lang_colors([k for k, _ in shares])
        counts = [max(1, round(s * n_cells)) for _, s in shares]
        counts[0] += n_cells - sum(counts)
        seq = [k for (k, _), n in zip(shares, counts) for _ in range(n)]
        svg.add("".join(f'<rect x="{bx + i * pitch:.1f}" y="{by}" width="{size}" height="{size + 6}" rx="2" fill="{colors[k]}" '
                        f'{led_attr(.5 + i * .025, i * .07, 4.4)}/>' for i, k in enumerate(seq)))
        x = bx
        svg.add('<g class="in" style="animation-delay:.9s">')
        for k, s in shares:
            svg.add(f'<rect x="{x}" y="{by + 36}" width="9" height="9" rx="2" fill="{colors[k]}"/>')
            x += 16 + svg.text(MONO, f"{k} {s * 100:.0f}%", x + 16, by + 45, 12, TXT2) + 22
        svg.add('</g>')
    else:
        svg.add("".join(f'<rect x="{bx + i * pitch:.1f}" y="{by}" width="{size}" height="{size + 6}" rx="2" fill="{OFF}"/>'
                        for i in range(n_cells)))
    return svg.save(card_file(p))


# ------------------------------------------------------------------- push
def push(data):
    H = 250
    n = (data.get("totals") or {}).get("commits")
    svg = Svg(W, H, f"git push origin main. github.com/{USER}")
    panel(svg, H)
    cmd, period = "git push origin main", 7.0
    cw = MONO6.width("a", 17)
    shift = f"translateX({len(cmd) * cw + 4:.1f}px)"
    typed = svg.keyframes(f"0%,6%{{transform:translateX(0);opacity:1}}30%{{transform:{shift};opacity:1}}"
                          f"31%,100%{{transform:{shift};opacity:0}}")
    svg.text(MONO6, "$", 60, 72, 17, V[4])
    svg.text(MONO6, cmd, 60 + 2 * cw, 72, 17, TXT)
    svg.add(f'<rect x="{60 + 2 * cw - 1:.1f}" y="52" width="{len(cmd) * cw + 6:.1f}" height="26" fill="{BG}" '
            f'style="animation:{typed} {period}s steps({len(cmd)}) infinite"/>')
    lines = [f"Enumerating objects: {n}, done." if n else "Enumerating objects: done.",
             f"Writing objects: 100% ({n}/{n}), done." if n else "Writing objects: 100%, done."]
    for i, line in enumerate(lines):
        show = svg.keyframes(f"0%,{34 + i * 6}%{{opacity:0}}{38 + i * 6}%,96%{{opacity:1}}100%{{opacity:0}}")
        svg.add(f'<g style="animation:{show} {period}s linear infinite">')
        svg.text(MONO, line, 60, 108 + i * 28, 15, TXT2)
        svg.add('</g>')
    cells, pitch = 72, 15
    rects = []
    for i in range(cells):
        a = 44 + i * 30 / cells
        k = svg.keyframes(f"0%,{a:.1f}%{{fill:{OFF}}}{a + 1.5:.1f}%,94%{{fill:{V[4] if i < cells - 1 else V[5]}}}100%{{fill:{OFF}}}")
        rects.append(f'<rect x="{60 + i * pitch}" y="170" width="11" height="18" rx="2" fill="{OFF}" style="animation:{k} {period}s {WATER} infinite"/>')
    svg.add("".join(rects))
    svg.text(MONO, f"github.com/{USER}", W - 60, 222, 13, TXT3, anchor="end")
    return svg.save("push.svg")


# ------------------------------------------------------------------- readme
def readme():
    rows = []
    for i in range(0, len(PROJECTS), 2):
        rows.append("\n".join(
            f'<a href="https://github.com/{p["repo"]}"><img src="assets/{card_file(p)}" width="49%" '
            f'alt="{p["repo"].split("/")[1]}: {p["desc"]}"></a>' for p in PROJECTS[i:i + 2]))
    parts = [
        f'<img src="assets/hero.svg" width="100%" alt="Sarah. {PROFILE["role"]}. {". ".join(PROFILE["lines"])}.">',
        '<img src="assets/about.svg" width="100%" alt="About, as a git log of my projects.">',
        f'<img src="assets/stack.svg" width="100%" alt="Stack: {", ".join(n for _, n in STACK)}.">',
        '<img src="assets/stats.svg" width="100%" alt="Stats from the GitHub API and the languages across my projects.">',
        '<img src="assets/streak.svg" width="100%" alt="Contribution calendar of the last 12 months.">',
        '<img src="assets/projects.svg" width="100%" alt="Projects">',
        "\n".join(rows),
        f'<img src="assets/push.svg" width="100%" alt="git push origin main. github.com/{USER}">',
    ]
    with open(os.path.join(HERE, "..", "README.md"), "w") as f:
        f.write("\n\n".join(parts) + "\n")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        os.remove(os.path.join(OUT, old))
    data = fetch()
    if os.environ.get("PROFILE_SAMPLE"):  # local preview only: a made-up calendar to check the layout
        import random
        random.seed(3)
        start = datetime.date.today() - datetime.timedelta(days=364)
        data["calendar"] = [[(start + datetime.timedelta(days=i)).isoformat(),
                             random.choice([0, 0, 1, 2, 3, 5, 8])] for i in range(365)]
        data["totals"] = {"contributions": sum(c for _, c in data["calendar"]), "commits": 640,
                          "repos_contributed": 6, "public_repos": 2}
    sizes = {"hero.svg": hero(), "about.svg": about(data), "stack.svg": stack(),
             "stats.svg": stats(data), "streak.svg": streak(data), "projects.svg": projects_heading()}
    for i, p in enumerate(PROJECTS):
        sizes[card_file(p)] = project_card(p, data, i)
    sizes["push.svg"] = push(data)
    readme()
    for name, size in sizes.items():
        print(f"{name:42} {size / 1024:6.1f} KB")
