"""Build the animated profile images in ../assets.

Design: a dark product page. A hero with a moving red glow, a bento grid of facts,
and one card per project with a small live scene that shows how the project works.
All text is shaped with HarfBuzz and turned into outlines, so the SVGs need no web
fonts. Motion uses CSS keyframes and SMIL, which both run inside GitHub README images.

To change a text, edit it below and push: the GitHub Action rebuilds the images.
Run locally:  pip install uharfbuzz fonttools  then  python .profile/build.py
"""
import datetime
import json
import os
import urllib.request

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
OUT = os.path.join(HERE, "..", "assets")
STATE = os.path.join(HERE, "latest.json")
USER = "SarinhaCoxinhaBR"

# ------------------------------------------------------------------- colours
T1 = "#F5F5F7"      # primary text
T2 = "#A1A1A6"      # secondary text
T3 = "#6E6E73"      # tertiary text
# Graphite: black and greys, silver highlights. Dark red is kept for live signals only.
RED = "#E5E5EA"      # silver highlight (progress, glows, selected states)
RED_DEEP = "#3A3A3E"  # deep grey for icon tiles
RED_SOFT = "#C7C7CC"  # links and small accents
SIGNAL = "#E0384F"   # live dots and the like button
ON_LIGHT = "#0B0B0C"  # marks drawn on silver
CHIP_TEXT = "#F5F5F7"
NODE = "#161618"
EASE = "cubic-bezier(.16,1,.3,1)"      # long, soft ease-out
EASE_IO = "cubic-bezier(.65,0,.35,1)"  # ease-in-out for moving things

# ------------------------------------------------------------------- content
PROJECTS = [
    dict(slug="relay", title="Relay", tags=["Module M321", "Class project", "In progress"],
         tagline="Messages that never get lost.",
         text="A chat system built from small services instead of one big app. Every message "
              "goes through RabbitMQ. A batch writer stores up to 500 messages in one "
              "transaction, and everyone in the room receives them live over Server-Sent Events.",
         stack=["Java 21", "Spring Boot 3", "RabbitMQ", "PostgreSQL 16", "Docker Compose", "Testcontainers"],
         url="github.com/SarinhaCoxinhaBR/it3b-m321"),
    dict(slug="bidrush", title="BidRush", tags=["Module M223", "Team of two"],
         tagline="Every bid, in real time.",
         text="A live auction platform. Users sign in with a JWT, bid on a lot and see each new "
              "price the moment it happens, pushed over STOMP. When two bids arrive at once, "
              "optimistic locking with @Version lets one win cleanly and loses nothing.",
         stack=["Java 21", "Spring Boot 3.3", "Spring Security", "JWT", "WebSocket", "H2"],
         url="github.com/StephanieHartmann/bidrush"),
    dict(slug="vibecheck", title="VibeCheck", tags=["Module M335", "Team of two"],
         tagline="Share a mood, not just a photo.",
         text="A social app where a post is a photo from the camera, a mood, the current place "
              "and a song from the Jamendo music API. The feed has comments, search, profiles "
              "and push notifications.",
         stack=["React Native", "Expo SDK 54", "Firebase Auth", "Firestore", "Jamendo API"],
         url="github.com/StephanieHartmann/vibecheckApp"),
    dict(slug="service-auftrag", title="Service Auftrag", tags=["Team project", "Legacy migration"],
         tagline="From order to invoice in five steps.",
         text="Order management for a service company, moved from one legacy PHP app to a "
              "Next.js front end and a PHP API. It handles capture, scheduling with a conflict "
              "check, work reports, billing and an A4 sheet ready to sign.",
         stack=["Next.js", "React 19", "TypeScript", "Tailwind CSS 4", "PHP", "Supabase"],
         url="github.com/StephanieHartmann/Cleaning_Service"),
    dict(slug="onlinecourses", title="Online Courses", tags=["REST API", "Team project"],
         tagline="Courses and lessons over a clean API.",
         text="A Spring Boot REST API for courses and their lessons, with full create, read, update "
              "and delete. One course has many lessons: deleting a course removes its lessons by "
              "cascade, and @JsonIgnore keeps the JSON free of endless loops.",
         stack=["Java", "Spring Boot", "Spring Data JPA", "H2", "Lombok", "Postman"],
         url="github.com/StephanieHartmann/onlinecourses"),
    dict(slug="lost-on-the-island", title="Lost on the Island", tags=["Java", "Team project"],
         tagline="A whole island in the terminal.",
         text="A text adventure. You wash up after a storm and explore sea, beach, jungle, cave "
              "and mountain by typing commands. Rooms, items, animals and the player are "
              "separate classes, and the game checks for victory after every move.",
         stack=["Java", "Maven", "OOP", "Command line"],
         url="github.com/StephanieHartmann/LostOnTheIslandGame"),
]

ALSO_BUILT = []  # smaller projects for one compact row each; empty while all projects get a full card

TOOLKIT = [
    ("Languages", [("Java", "M223, M321"), ("JavaScript", "M323"), ("TypeScript", ""),
                   ("PHP", "M183, M450"), ("SQL", ""), ("Python", "")]),
    ("Frameworks", [("Spring Boot", "M223, M321"), ("Spring Security", "M223"), ("React", ""),
                    ("Next.js", ""), ("React Native", "M335"), ("Expo", "M335")]),
    ("Data", [("PostgreSQL", "M321"), ("MySQL", "M183"), ("H2", "M223"),
              ("Supabase", ""), ("Firebase", "M335")]),
    ("Infrastructure", [("Docker", "M347"), ("Docker Compose", "M321, M347"), ("RabbitMQ", "M321"),
                        ("Git", ""), ("GitHub Actions", "")]),
    ("Practice", [("Automated tests", "M450"), ("Testcontainers", "M321"), ("Postman", ""),
                  ("Web security", "M183"), ("Process docs", "M254")]),
]


# ------------------------------------------------------------------- latest push
def latest_push():
    """Most recently pushed public repo of the user, except this profile repo.
    Keeps the last saved value when the GitHub API cannot be reached."""
    saved = {"repo": "it3b-m321", "date": "2026-12-04"}
    if os.path.exists(STATE):
        with open(STATE) as f:
            saved = json.load(f)
    url = f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=10"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            repos = json.load(response)
        for repo in repos:
            if repo["name"].lower() != USER.lower():
                saved = {"repo": repo["name"], "date": repo["pushed_at"][:10]}
                break
    except Exception as error:
        print("GitHub API not reachable, keeping saved value:", error)
    with open(STATE, "w") as f:
        json.dump(saved, f, indent=2)
        f.write("\n")
    day = datetime.date.fromisoformat(saved["date"])
    return saved["repo"], f"{day.day} {day.strftime('%B')} {day.year}"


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
        hb.shape(self.font, buf, {"kern": True, "liga": True})
        return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def width(self, text, size, track=0.0):
        g = self.shape(text)
        return sum(a for _, a, _, _ in g) * size / self.upm + track * size * max(len(g) - 1, 0)

    def outline(self, gid):
        pen = SVGPathPen(None, ntos=lambda v: f"{v:.0f}")
        self.font.draw_glyph_with_pen(gid, TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        return pen.getCommands()


SANS = Face("SchibstedGrotesk.ttf", "a", wght=400)
SANS5 = Face("SchibstedGrotesk.ttf", "b", wght=500)
SANS6 = Face("SchibstedGrotesk.ttf", "c", wght=600)
SANS7 = Face("SchibstedGrotesk.ttf", "d", wght=720)
SANS8 = Face("SchibstedGrotesk.ttf", "e", wght=820)
MONO = Face("JetBrainsMono.ttf", "m", wght=400)
MONO5 = Face("JetBrainsMono.ttf", "n", wght=560)


# ------------------------------------------------------------------- svg document
class Svg:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.glyphs = {}
        self.defs = []
        self.css = []
        self.parts = []
        self.n = 0

    def uid(self, prefix="u"):
        self.n += 1
        return f"{prefix}{self.n}"

    def add(self, s):
        self.parts.append(s)

    def glyph_uses(self, face, txt, x, y, size, anchor="start", track=0.0):
        w = face.width(txt, size, track)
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
            x += adv * s + track * size
        return f'<g transform="scale({s:.5f})">{"".join(uses)}</g>', w

    def text(self, face, txt, x, y, size, fill, anchor="start", track=0.0):
        g, w = self.glyph_uses(face, txt, x, y, size, anchor, track)
        self.add(f'<g fill="{fill}">{g}</g>')
        return w

    def tstr(self, face, txt, x, y, size, fill, anchor="start", track=0.0):
        """Same as text() but returns the markup instead of adding it."""
        g, _ = self.glyph_uses(face, txt, x, y, size, anchor, track)
        return f'<g fill="{fill}">{g}</g>'

    def para(self, face, txt, x, y, size, fill, width, lead):
        lines, cur = [], ""
        for word in txt.split():
            trial = f"{cur} {word}".strip()
            if face.width(trial, size) <= width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
        for i, line in enumerate(lines):
            self.text(face, line, x, y + i * lead, size, fill)
        return y + (len(lines) - 1) * lead

    def masked(self, face, txt, x, y, size, paint, anchor="start", track=0.0):
        """Text used as a mask, so a gradient (and a moving sheen) can fill it."""
        g, w = self.glyph_uses(face, txt, x, y, size, anchor, track)
        mid = self.uid("mask")
        self.defs.append(f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{self.w}" height="{self.h}">'
                         f'<g fill="#fff">{g}</g></mask>')
        self.add(f'<g mask="url(#{mid})">{paint}</g>')
        return w

    def keyframes(self, period, stops, ease=EASE):
        """Keyframes for an infinite loop. stops: [(seconds, 'css'), ...]"""
        name = self.uid("k")
        body = "".join(f"{100 * t / period:.3f}%{{{p};animation-timing-function:{ease}}}" for t, p in stops)
        self.css.append(f"@keyframes {name}{{{body}}}")
        return f"{name} {period}s infinite"

    def cycle(self, period, start, end, dist=14):
        """One state of a crossfade carousel: slides in at start, out at end."""
        hide_in = f"opacity:0;transform:translateY({dist}px)"
        show = "opacity:1;transform:translateY(0)"
        hide_out = f"opacity:0;transform:translateY(-{dist}px)"
        # the next state starts to arrive while the previous one leaves, so there is no empty gap
        arrive = max(start - 0.3, 0)
        stops = []
        if arrive > 0:
            stops.append((0, hide_in))
        stops += [(arrive, hide_in), (arrive + 0.6, show), (end - 0.35, show), (end, hide_out)]
        if end < period:
            stops.append((period, hide_out))
        return self.keyframes(period, stops)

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
    f".in{{animation:in 1.4s {EASE} both}}"
    f".pop{{transform-box:fill-box;transform-origin:center;animation:pop .9s {EASE} both}}"
    ".fb{transform-box:fill-box;transform-origin:center}"
    "@keyframes in{from{opacity:0;transform:translateY(26px)}}"
    "@keyframes pop{from{opacity:0;transform:scale(.6)}}"
    f".pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s {EASE} infinite}}"
    "@keyframes pulse{0%{transform:scale(1);opacity:.7}70%,100%{transform:scale(3.2);opacity:0}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}.alt{display:none}.pulse{opacity:0}}"
)

COMMON_DEFS = (
    '<linearGradient id="cardfill" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#161618"/><stop offset="1" stop-color="#0A0A0B"/></linearGradient>'
    '<linearGradient id="cardline" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#fff" stop-opacity=".18"/><stop offset=".35" stop-color="#fff" stop-opacity=".06"/>'
    '<stop offset="1" stop-color="#fff" stop-opacity=".04"/></linearGradient>'
    '<linearGradient id="stagefill" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#101012"/><stop offset="1" stop-color="#070708"/></linearGradient>'
    f'<radialGradient id="glow"><stop offset="0" stop-color="{RED}" stop-opacity=".22"/>'
    f'<stop offset=".45" stop-color="{RED_DEEP}" stop-opacity=".2"/><stop offset="1" stop-color="{RED_DEEP}" stop-opacity="0"/></radialGradient>'
    '<linearGradient id="metal" x1="0" y1="0" x2="0" y2="1">'
    '<stop offset="0" stop-color="#FFFFFF"/><stop offset=".55" stop-color="#E3E3E8"/>'
    '<stop offset="1" stop-color="#86868B"/></linearGradient>'
    '<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/>'
    '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
    '<linearGradient id="h2grad" x1="0" y1="0" x2="1" y2="0">'
    '<stop offset="0" stop-color="#F5F5F7"/><stop offset="1" stop-color="#9E9EA4"/></linearGradient>'
    '<pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">'
    '<circle cx="1" cy="1" r="1" fill="#fff" fill-opacity=".07"/></pattern>'
    '<filter id="grain" x="0" y="0" width="100%" height="100%">'
    '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
    '<feColorMatrix type="saturate" values="0"/></filter>'
)


# ------------------------------------------------------------------- building blocks
def delay(d):
    return f' style="animation-delay:{d:.2f}s"'


def card(svg, x, y, w, h, r=30):
    svg.add(f'<rect x="{x + .6}" y="{y + .6}" width="{w - 1.2}" height="{h - 1.2}" rx="{r}" '
            f'fill="url(#cardfill)" stroke="url(#cardline)" stroke-width="1.2"/>')


def live_dot(svg, x, y, r=4.5):
    svg.add(f'<circle class="pulse" cx="{x}" cy="{y}" r="{r}" fill="{SIGNAL}"/>'
            f'<circle cx="{x}" cy="{y}" r="{r}" fill="{SIGNAL}"/>')


def pill(svg, x, y, label, dot=False, size=14.5, h=34):
    """Rounded tag. (x, y) is the top left corner. Returns its width."""
    pad = 15
    w = SANS5.width(label, size) + 2 * pad + (16 if dot else 0)
    svg.add(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="#fff" fill-opacity=".05" '
            f'stroke="#fff" stroke-opacity=".13"/>')
    tx = x + pad
    if dot:
        live_dot(svg, x + pad + 3.5, y + h / 2, 3.5)
        tx += 16
    svg.text(SANS5, label, tx, y + h / 2 + size * .36, size, "#D8D8DC")
    return w


def check(x, y, s=1.0, color="#fff"):
    return (f'<path d="M{x - 6 * s:.1f} {y:.1f} l{4.2 * s:.1f} {4.2 * s:.1f} l{8 * s:.1f} {-8.5 * s:.1f}" fill="none" '
            f'stroke="{color}" stroke-width="{2.4 * s:.1f}" stroke-linecap="round" stroke-linejoin="round"/>')


def mover(path, period, a, b, offset=0.0, r=4.2, color="#FFFFFF"):
    """A glowing dot that travels along `path` between seconds a and b of each loop (SMIL)."""
    ka, kb = a / period, b / period
    begin = f"{-offset:.2f}s"
    return (f'<g opacity="0"><circle r="{r * 2.6:.1f}" fill="{RED}" opacity=".28"/><circle r="{r}" fill="{color}"/>'
            f'<animateMotion dur="{period}s" begin="{begin}" repeatCount="indefinite" path="{path}" '
            f'keyPoints="0;0;1;1" keyTimes="0;{ka:.4f};{kb:.4f};1" calcMode="spline" '
            f'keySplines="0 0 1 1;.45 0 .25 1;0 0 1 1"/>'
            f'<animate attributeName="opacity" dur="{period}s" begin="{begin}" repeatCount="indefinite" '
            f'values="0;0;1;1;0;0" keyTimes="0;{ka:.4f};{ka + .015:.4f};{kb - .015:.4f};{kb:.4f};1"/></g>')


# ------------------------------------------------------------------- hero
def hero():
    W, H = 1200, 600
    svg = Svg(W, H, "Sarah. Full-stack and mobile developer in training, Informatiker EFZ.")
    svg.defs.append(f'<clipPath id="heroclip"><rect width="{W}" height="{H}" rx="34"/></clipPath>'
                    '<radialGradient id="b1"><stop offset="0" stop-color="#5A5A60" stop-opacity=".75"/>'
                    '<stop offset="1" stop-color="#5A5A60" stop-opacity="0"/></radialGradient>'
                    '<radialGradient id="b2"><stop offset="0" stop-color="#2C2C30" stop-opacity=".9"/>'
                    '<stop offset="1" stop-color="#2C2C30" stop-opacity="0"/></radialGradient>'
                    '<radialGradient id="b3"><stop offset="0" stop-color="#C7C7CC" stop-opacity=".28"/>'
                    '<stop offset="1" stop-color="#C7C7CC" stop-opacity="0"/></radialGradient>'
                    '<linearGradient id="horizon" x1="0" y1="0" x2="1" y2="0">'
                    '<stop offset="0" stop-color="#FFFFFF" stop-opacity="0"/><stop offset=".5" stop-color="#FFFFFF"/>'
                    '<stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>'
                    '<linearGradient id="h2fill" x1="0" y1="0" x2="1" y2="0">'
                    '<stop offset="0" stop-color="#8E8E93"/><stop offset=".5" stop-color="#F5F5F7"/>'
                    '<stop offset="1" stop-color="#8E8E93"/></linearGradient>')
    svg.css.append(
        f".aur{{animation:aur 2.4s {EASE} both}}@keyframes aur{{from{{opacity:0}}}}"
        f".d1{{animation:d1 19s {EASE_IO} infinite alternate}}@keyframes d1{{to{{transform:translate(260px,-70px) scale(1.15)}}}}"
        f".d2{{animation:d2 23s {EASE_IO} infinite alternate}}@keyframes d2{{to{{transform:translate(-300px,-40px) scale(.9)}}}}"
        f".d3{{animation:d3 15s {EASE_IO} infinite alternate}}@keyframes d3{{to{{transform:translate(160px,-90px) scale(1.3)}}}}"
        f".hz{{animation:hz 6s {EASE_IO} infinite alternate}}@keyframes hz{{from{{opacity:.45}}}}"
        f".rise{{animation:rise 1.8s {EASE} both}}@keyframes rise{{from{{opacity:0;transform:translateY(40px) scale(.97)}}}}"
        ".rise{transform-box:fill-box;transform-origin:center bottom}"
        f".sh{{animation:sh 7s {EASE_IO} 2.2s infinite both}}"
        "@keyframes sh{0%{transform:translateX(-520px)}38%,100%{transform:translateX(1260px)}}"
    )
    svg.add('<g clip-path="url(#heroclip)">')
    svg.add(f'<rect width="{W}" height="{H}" fill="#000"/>')
    svg.add('<g class="aur">'
            '<g class="d2"><ellipse cx="900" cy="590" rx="560" ry="340" fill="url(#b2)"/></g>'
            '<g class="d1"><ellipse cx="300" cy="610" rx="520" ry="310" fill="url(#b1)"/></g>'
            '<g class="d3"><ellipse cx="640" cy="650" rx="360" ry="200" fill="url(#b3)"/></g>'
            '</g>')
    # planet horizon: a huge circle whose top edge glows
    svg.add('<g class="aur" style="animation-delay:.6s"><g class="hz">'
            '<circle cx="600" cy="2085" r="1560" fill="#000" fill-opacity=".72"/>'
            '<circle cx="600" cy="2085" r="1560" fill="none" stroke="url(#horizon)" stroke-width="14" stroke-opacity=".18"/>'
            '<circle cx="600" cy="2085" r="1560" fill="none" stroke="url(#horizon)" stroke-width="1.6"/></g></g>')
    svg.add(f'<rect width="{W}" height="{H}" filter="url(#grain)" opacity=".06"/>')

    label = "Apprentice application developer, Informatiker EFZ"
    pw = SANS5.width(label, 15) + 30 + 16
    svg.add(f'<g class="in"{delay(.2)}>')
    pill(svg, 600 - pw / 2, 104, label, dot=True, size=15, h=38)
    svg.add('</g>')

    # the name: metallic, with a light sweep across it every few seconds
    svg.add(f'<g class="rise"{delay(.35)}>')
    svg.masked(SANS8, "Sarah", 600, 338, 214, f'<rect x="0" y="126" width="{W}" height="240" fill="url(#metal)"/>'
               f'<rect class="sh" x="0" y="126" width="300" height="240" fill="url(#sheen)" opacity=".55"/>',
               anchor="middle", track=-0.045)
    svg.add('</g>')

    svg.add(f'<g class="in"{delay(.75)}>')
    svg.masked(SANS6, "Full-stack and mobile developer in training.", 600, 418, 40,
               f'<rect x="80" y="374" width="1040" height="60" fill="url(#h2fill)"/>', anchor="middle", track=-0.015)
    svg.add('</g>')
    svg.add(f'<g class="in"{delay(.95)}>')
    svg.text(SANS, "Spring Boot APIs. React and Next.js front ends. React Native apps. Docker underneath.",
             600, 472, 21, T2, anchor="middle")
    svg.add('</g>')
    svg.add('</g>')
    svg.add(f'<rect x=".6" y=".6" width="{W - 1.2}" height="{H - 1.2}" rx="34" fill="none" stroke="#fff" stroke-opacity=".09"/>')
    return svg.save("hero.svg")


# ------------------------------------------------------------------- bento
def bento(latest_repo, latest_when):
    W, G = 1200, 20
    cw = (W - 2 * G) / 3
    H = 320 + G + 360
    svg = Svg(W, H, f"About Sarah. From the database to the screen. {len(PROJECTS)} projects built in 2025 to 2026. Languages: German, "
                    f"English, Portuguese. Now: distributed systems. Latest push: {latest_repo}, {latest_when}.")

    # about (wide)
    x, y, w, h = 0, 0, 2 * cw + G, 320
    svg.add(f'<g class="in"{delay(.1)}>')
    card(svg, x, y, w, h)
    svg.add(f'<ellipse cx="{x + w - 40:.1f}" cy="{y + 40}" rx="260" ry="180" fill="url(#glow)" opacity=".35"/>')
    svg.text(SANS5, "About", x + 44, y + 64, 17, T2)
    svg.text(SANS7, "From the database to the screen.", x + 44, y + 138, 42, T1, track=-0.025)
    svg.para(SANS, "I build features end to end: the API, the interface and the containers that "
                   "run them. Most of my projects come from my apprenticeship, and each one "
                   "focused on one hard problem.", x + 44, y + 196, 19.5, T2, w - 120, 30)
    svg.add('</g>')

    # projects counter with an odometer
    x = 2 * cw + 2 * G
    svg.add(f'<g class="in"{delay(.25)}>')
    card(svg, x, y, cw, h)
    svg.text(SANS5, "Projects", x + 40, y + 64, 17, T2)
    clip = svg.uid("clip")
    svg.defs.append(f'<clipPath id="{clip}"><rect x="{x + 30:.1f}" y="{y + 92}" width="180" height="150"/></clipPath>')
    count = len(PROJECTS) + len(ALSO_BUILT)
    svg.css.append(f".odo{{animation:odo 2.6s {EASE} .6s both}}@keyframes odo{{from{{transform:translateY({count * 180}px)}}}}")
    digits = "".join(svg.tstr(SANS8, str(k), x + 38, y + 226 - (count - k) * 180, 160, "url(#metal)") for k in range(count + 1))
    svg.add(f'<g clip-path="url(#{clip})"><g class="odo">{digits}</g></g>')
    svg.text(SANS, "built in 2025–2026", x + 40, y + 272, 18, T2)
    for i in range(count):
        svg.add(f'<rect class="pop" style="animation-delay:{2.2 + i * .12:.2f}s" x="{x + cw - 64 - (count - 1 - i) * 22:.1f}" '
                f'y="{y + 54}" width="14" height="14" rx="4" fill="{RED}" fill-opacity="{.3 + i * .14:.2f}"/>')
    svg.add('</g>')

    # stack orbit
    y2 = 320 + G
    x, h = 0, 360
    svg.add(f'<g class="in"{delay(.4)}>')
    card(svg, x, y2, cw, h)
    svg.text(SANS5, "Core stack", x + 40, y2 + 64, 17, T2)
    cx, cy = x + cw / 2, y2 + 200
    orbits = [(122, 64, 36, ["Java", "Spring Boot", "React", "Next.js", "Docker", "PostgreSQL"])]
    for rx, ry, _, _ in orbits:
        svg.add(f'<ellipse cx="{cx:.1f}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="#fff" stroke-opacity=".09"/>')
    svg.add(f'<ellipse cx="{cx:.1f}" cy="{cy}" rx="78" ry="40" fill="none" stroke="#fff" stroke-opacity=".06"/>'
            f'<circle cx="{cx:.1f}" cy="{cy}" r="60" fill="url(#glow)"/>'
            f'<circle cx="{cx:.1f}" cy="{cy}" r="13" fill="{RED}"/><circle class="pulse" cx="{cx:.1f}" cy="{cy}" r="13" fill="{RED}"/>')
    for rx, ry, dur, names in orbits:
        path = f"M{cx + rx:.1f} {cy} A{rx} {ry} 0 1 1 {cx - rx:.1f} {cy} A{rx} {ry} 0 1 1 {cx + rx:.1f} {cy}"
        for i, name in enumerate(names):
            tw = SANS5.width(name, 13.5)
            chip = (f'<rect x="{-tw / 2 - 11:.1f}" y="-14" width="{tw + 22:.1f}" height="28" rx="14" fill="#1C1617" '
                    f'stroke="#fff" stroke-opacity=".16"/>' + svg.tstr(SANS5, name, 0, 5, 13.5, "#E8E8EC", anchor="middle"))
            svg.add(f'<g>{chip}<animateMotion dur="{dur}s" begin="{-dur * i / len(names):.2f}s" '
                    f'repeatCount="indefinite" path="{path}"/></g>')
    svg.text(SANS, "The tools I reach for first", x + 40, y2 + h - 36, 15.5, T3)
    svg.add('</g>')

    # languages carousel
    x = cw + G
    svg.add(f'<g class="in"{delay(.5)}>')
    card(svg, x, y2, cw, h)
    svg.text(SANS5, "Languages", x + 40, y2 + 64, 17, T2)
    for i, word in enumerate(["Hallo.", "Hello.", "Olá."]):
        anim = svg.cycle(7.5, i * 2.5, (i + 1) * 2.5, dist=34)
        cls = "" if i == 0 else ' class="alt"'
        svg.add(f'<g{cls}><g style="animation:{anim}">')
        svg.masked(SANS8, word, x + 40, y2 + 214, 84,
                   f'<rect x="{x:.1f}" y="{y2 + 120}" width="{cw:.1f}" height="120" fill="url(#metal)"/>', track=-0.035)
        svg.add('</g></g>')
    svg.text(SANS6, "German, English, Portuguese", x + 40, y2 + 270, 19, T1)
    svg.text(SANS, "Working languages", x + 40, y2 + 298, 16.5, T2)
    svg.add('</g>')

    # now
    x = 2 * (cw + G)
    svg.add(f'<g class="in"{delay(.6)}>')
    card(svg, x, y2, cw, h)
    live_dot(svg, x + 46, y2 + 58)
    svg.text(SANS5, "Now", x + 60, y2 + 64, 17, T2)
    svg.text(SANS7, "Distributed systems", x + 40, y2 + 128, 30, T1, track=-0.02)
    svg.text(SANS, "Relay, module M321", x + 40, y2 + 160, 17.5, T2)
    svg.add(f'<line x1="{x + 40:.1f}" y1="{y2 + 196}" x2="{x + cw - 40:.1f}" y2="{y2 + 196}" stroke="#fff" stroke-opacity=".08"/>')
    svg.text(SANS5, "Latest push", x + 40, y2 + 238, 15.5, T2)
    svg.text(MONO5, latest_repo, x + 40, y2 + 276, 22, T1)
    svg.text(SANS, latest_when, x + 40, y2 + 306, 16.5, T2)
    svg.text(SANS, "Updates every morning", x + 40, y2 + h - 30, 14, T3)
    svg.add('</g>')
    return svg.save("bento.svg")


# ------------------------------------------------------------------- project scenes
# Every scene draws into a stage of 564 x 464 with its top left corner at (sx, sy).

def scene_relay(svg, sx, sy):
    T = 4.5
    beat = T / 3  # three messages per loop

    def node(cx, cy, name, sub, glow_at, period):
        w, h = 150, 60
        anim = svg.keyframes(period, [(0, "opacity:0"), (glow_at, "opacity:0"), (glow_at + .12, "opacity:1"),
                                      (min(glow_at + .9, period), "opacity:0")] + ([(period, "opacity:0")] if glow_at + .9 < period else []))
        return (f'<rect x="{sx + cx - w / 2 - 4}" y="{sy + cy - h / 2 - 4}" width="{w + 8}" height="{h + 8}" rx="18" '
                f'fill="none" stroke="{RED}" stroke-width="2" style="animation:{anim}"/>'
                f'<rect x="{sx + cx - w / 2}" y="{sy + cy - h / 2}" width="{w}" height="{h}" rx="15" fill="{NODE}" '
                f'stroke="#fff" stroke-opacity=".14"/>'
                + svg.tstr(MONO5, name, sx + cx, sy + cy - 3, 14.5, "#ECECF0", anchor="middle")
                + svg.tstr(SANS, sub, sx + cx, sy + cy + 17, 12, T2, anchor="middle"))

    e1 = f"M{sx + 165} {sy + 86} H{sx + 207}"
    e2 = f"M{sx + 357} {sy + 86} H{sx + 399}"
    e3 = f"M{sx + 474} {sy + 116} V{sy + 202}"
    e4 = f"M{sx + 474} {sy + 262} V{sy + 348}"
    e5 = f"M{sx + 430} {sy + 116} C{sx + 430} {sy + 200} {sx + 190} {sy + 196} {sx + 190} {sy + 270}"
    for d in (e1, e2, e3, e4, e5):
        svg.add(f'<path d="{d}" fill="none" stroke="#fff" stroke-opacity=".14" stroke-width="1.4" stroke-dasharray="3 5"/>')
    svg.add(node(90, 86, "client", "POST /messages", 0.02, beat))
    svg.add(node(282, 86, "chat-service", "Spring Boot", 0.55, beat))
    svg.add(node(474, 86, "RabbitMQ", "fanout + queue", 1.1, beat))
    svg.add(node(474, 232, "batch-writer", "500 msgs or 200 ms", 1.75 - beat, beat))
    svg.add(node(474, 378, "PostgreSQL", "one transaction", 3.3, T))
    for ax in (130, 190, 250):
        anim = svg.keyframes(beat, [(0, "opacity:0"), (0.42, "opacity:0"), (0.52, "opacity:1"), (1.2, "opacity:0"), (beat, "opacity:0")])
        svg.add(f'<circle cx="{sx + ax}" cy="{sy + 300}" r="22" fill="none" stroke="{RED}" stroke-width="2" style="animation:{anim}"/>'
                f'<circle cx="{sx + ax}" cy="{sy + 300}" r="18" fill="{NODE}" stroke="#fff" stroke-opacity=".16"/>'
                f'<circle cx="{sx + ax}" cy="{sy + 295}" r="5.5" fill="#fff" fill-opacity=".55"/>'
                f'<path d="M{sx + ax - 9} {sy + 310} a9 7 0 0 1 18 0" fill="#fff" fill-opacity=".55"/>')
    svg.text(MONO, "live clients over SSE", sx + 190, sy + 350, 12.5, T2, anchor="middle")
    for k in range(3):
        off = k * beat
        svg.add(mover(e1, T, 0.05, 0.55, off) + mover(e2, T, 0.6, 1.1, off) +
                mover(e5, T, 1.2, 2.0, off) + mover(e3, T, 1.2, 1.75, off))
    svg.add(mover(e4, T, 2.7, 3.3, 0, r=6.5))


def scene_bidrush(svg, sx, sy):
    T = 8.0
    svg.add(f'<rect x="{sx + 20}" y="{sy + 20}" width="524" height="424" rx="18" fill="#120E0F" stroke="#fff" stroke-opacity=".12"/>'
            f'<line x1="{sx + 20}" y1="{sy + 62}" x2="{sx + 544}" y2="{sy + 62}" stroke="#fff" stroke-opacity=".08"/>')
    for i in range(3):
        svg.add(f'<circle cx="{sx + 44 + i * 18}" cy="{sy + 41}" r="5.5" fill="#fff" fill-opacity=".16"/>')
    svg.add(f'<rect x="{sx + 172}" y="{sy + 29}" width="220" height="24" rx="12" fill="#fff" fill-opacity=".05"/>')
    svg.text(MONO, "localhost:8080/auctions/42", sx + 282, sy + 45.5, 11.5, T2, anchor="middle")

    lx, ly = sx + 44, sy + 84
    svg.add(f'<rect x="{lx}" y="{ly}" width="236" height="150" rx="14" fill="url(#stagefill)" stroke="#fff" stroke-opacity=".08"/>'
            f'<ellipse cx="{lx + 118}" cy="{ly + 150}" rx="120" ry="40" fill="url(#glow)" opacity=".6"/>'
            f'<rect x="{lx + 68}" y="{ly + 46}" width="100" height="66" rx="10" fill="#2A2223" stroke="#fff" stroke-opacity=".2"/>'
            f'<rect x="{lx + 80}" y="{ly + 38}" width="26" height="10" rx="3" fill="#2A2223" stroke="#fff" stroke-opacity=".2"/>'
            f'<circle cx="{lx + 118}" cy="{ly + 79}" r="22" fill="#0B0909" stroke="#fff" stroke-opacity=".3" stroke-width="2"/>'
            f'<circle cx="{lx + 118}" cy="{ly + 79}" r="11" fill="#48484A"/><circle cx="{lx + 113}" cy="{ly + 74}" r="3.5" fill="#fff" fill-opacity=".7"/>')
    svg.text(SANS6, "Vintage camera", lx, ly + 180, 18, T1)
    svg.text(SANS, "Lot 42", lx, ly + 202, 13.5, T2)
    svg.text(SANS5, "Current bid", lx, ly + 244, 13.5, T2)
    for i, price in enumerate(["CHF 1'240", "CHF 1'265", "CHF 1'290", "CHF 1'310"]):
        anim = svg.cycle(T, i * 2, (i + 1) * 2, dist=18)
        cls = ' class="alt"' if i < 3 else ""
        svg.add(f'<g{cls}><g style="animation:{anim}">' + svg.tstr(SANS7, price, lx, ly + 290, 38, T1, track=-0.02) + '</g></g>')
    live_dot(svg, lx + 5, ly + 320, 3.5)
    svg.text(SANS5, "Live, ends in 2 min", lx + 16, ly + 325, 13.5, RED_SOFT)

    bx, by = sx + 312, sy + 84
    svg.text(SANS5, "Bids", bx, by + 14, 14, T2)
    row_h, top = 54, by + 30
    bids = [("mia", "1'310"), ("leo", "1'290"), ("sam", "1'265"), ("ana", "1'240"),
            ("leo", "1'215"), ("mia", "1'190"), ("joe", "1'160")]
    clip = svg.uid("clip")
    svg.defs.append(f'<clipPath id="{clip}"><rect x="{bx - 6}" y="{top}" width="226" height="{row_h * 4}"/></clipPath>')
    flash = svg.keyframes(2.0, [(0, "fill-opacity:.1"), (0.65, "fill-opacity:.1"), (0.85, "fill-opacity:.28"), (1.8, "fill-opacity:.1"), (2.0, "fill-opacity:.1")])
    svg.add(f'<rect x="{bx - 6}" y="{top + 3}" width="226" height="{row_h - 6}" rx="12" fill="{RED}" fill-opacity=".1" '
            f'stroke="{RED}" stroke-opacity=".35" style="animation:{flash}"/>')
    rows = []
    for i, (name, amount) in enumerate(bids):
        ry = top + i * row_h
        rows.append(f'<circle cx="{bx + 18}" cy="{ry + row_h / 2}" r="14" fill="#241C1D"/>'
                    + svg.tstr(SANS6, name[0].upper(), bx + 18, ry + row_h / 2 + 5, 13, T1, anchor="middle")
                    + svg.tstr(SANS5, name, bx + 42, ry + row_h / 2 + 5, 14.5, T1)
                    + svg.tstr(MONO5, amount, bx + 206, ry + row_h / 2 + 5, 14, T1, anchor="end"))
    anim = svg.keyframes(T, [(0, f"transform:translateY(-{3 * row_h}px);opacity:0"), (0.4, f"transform:translateY(-{3 * row_h}px);opacity:1"),
                             (2, f"transform:translateY(-{3 * row_h}px);opacity:1"), (2.7, f"transform:translateY(-{2 * row_h}px);opacity:1"),
                             (4, f"transform:translateY(-{2 * row_h}px);opacity:1"), (4.7, f"transform:translateY(-{row_h}px);opacity:1"),
                             (6, f"transform:translateY(-{row_h}px);opacity:1"), (6.7, "transform:translateY(0);opacity:1"),
                             (7.7, "transform:translateY(0);opacity:1"), (8, "transform:translateY(0);opacity:0")])
    svg.add(f'<g clip-path="url(#{clip})"><g style="animation:{anim}">{"".join(rows)}</g></g>')
    svg.add(f'<line x1="{bx}" y1="{top + row_h * 4 + 18}" x2="{bx + 214}" y2="{top + row_h * 4 + 18}" stroke="#fff" stroke-opacity=".08"/>')
    svg.text(MONO, "@Version 7", bx, top + row_h * 4 + 46, 12.5, T2)
    svg.text(SANS, "checked on every bid", bx + 214, top + row_h * 4 + 46, 12.5, RED_SOFT, anchor="end")


def scene_vibecheck(svg, sx, sy):
    px, py, pw, ph = sx + 44, sy + 14, 216, 436
    svg.add(f'<ellipse cx="{px + pw / 2}" cy="{py + ph - 20}" rx="190" ry="60" fill="url(#glow)" opacity=".7"/>'
            f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="42" fill="#0A0808" stroke="#4A3D3F" stroke-width="2.5"/>'
            f'<rect x="{px + 8}" y="{py + 8}" width="{pw - 16}" height="{ph - 16}" rx="34" fill="#120E0F"/>'
            f'<rect x="{px + pw / 2 - 34}" y="{py + 18}" width="68" height="20" rx="10" fill="#000"/>')
    x0, y0 = px + 20, py + 50
    svg.text(SANS7, "VibeCheck", x0, y0 + 20, 16, T1)
    svg.add(f'<circle cx="{x0 + 12}" cy="{y0 + 50}" r="12" fill="#3A2B2D"/>')
    svg.text(SANS6, "lena", x0 + 32, y0 + 47, 12.5, T1)
    svg.text(SANS, "Lake Zurich", x0 + 32, y0 + 62, 11, T2)
    clip = svg.uid("clip")
    phx, phy, phw, phh = x0, y0 + 76, 176, 170
    svg.defs.append(f'<clipPath id="{clip}"><rect x="{phx}" y="{phy}" width="{phw}" height="{phh}" rx="14"/></clipPath>'
                    '<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1C1C1E"/>'
                    '<stop offset=".6" stop-color="#48484A"/><stop offset="1" stop-color="#A1A1A6"/></linearGradient>')
    svg.css.append(f".kb{{transform-box:fill-box;transform-origin:center;animation:kb 9s {EASE_IO} infinite alternate}}"
                   "@keyframes kb{to{transform:scale(1.12) translateX(-6px)}}")
    svg.add(f'<g clip-path="url(#{clip})"><g class="kb">'
            f'<rect x="{phx}" y="{phy}" width="{phw}" height="{phh}" fill="url(#sky)"/>'
            f'<circle cx="{phx + 118}" cy="{phy + 96}" r="26" fill="#F5F5F7" fill-opacity=".9"/>'
            f'<path d="M{phx} {phy + 130} Q{phx + 50} {phy + 92} {phx + 98} {phy + 122} T{phx + phw} {phy + 112} V{phy + phh} H{phx}z" fill="#0E0E10"/>'
            f'<rect x="{phx}" y="{phy + 140}" width="{phw}" height="30" fill="#1C1C1E" fill-opacity=".8"/>'
            f'<path d="M{phx + 30} {phy + 150} h60 M{phx + 104} {phy + 158} h46" stroke="#F5F5F7" stroke-opacity=".35" stroke-width="2"/>'
            '</g></g>')
    my = phy + phh + 14
    for i, mood in enumerate(["Calm", "Happy", "Focused"]):
        anim = svg.cycle(9, i * 3, (i + 1) * 3, dist=10)
        cls = "" if i == 0 else ' class="alt"'
        tw = SANS6.width(mood, 12.5)
        svg.add(f'<g{cls}><g style="animation:{anim}"><rect x="{x0}" y="{my}" width="{tw + 26:.1f}" height="26" rx="13" '
                f'fill="{RED}" fill-opacity=".18" stroke="{RED}" stroke-opacity=".5"/>'
                + svg.tstr(SANS6, mood, x0 + 13, my + 17.5, 12.5, CHIP_TEXT) + '</g></g>')
    svg.css.append(f".heart{{transform-box:fill-box;transform-origin:center;animation:heart 4s {EASE} 1s infinite}}"
                   "@keyframes heart{0%,100%{transform:scale(1)}8%{transform:scale(1.35)}16%{transform:scale(1)}}")
    hx, hy = x0 + 128, my + 13
    svg.add(f'<path class="heart" d="M{hx} {hy + 6} l-7 -7 a4.5 4.5 0 0 1 7 -5.5 a4.5 4.5 0 0 1 7 5.5z" fill="{SIGNAL}"/>')
    for i, n in enumerate(["23", "24"]):
        anim = svg.keyframes(4, [(0, f"opacity:{1 - i}"), (1.05, f"opacity:{1 - i}"), (1.3, f"opacity:{i}"),
                                 (3.7, f"opacity:{i}"), (4, f"opacity:{1 - i}")])
        cls = ' class="alt"' if i == 0 else ""
        svg.add(f'<g{cls} style="animation:{anim}">' + svg.tstr(SANS6, n, hx + 12, hy + 4, 12.5, T1) + '</g>')
    ny = my + 40
    svg.add(f'<rect x="{x0}" y="{ny}" width="176" height="52" rx="12" fill="#fff" fill-opacity=".05"/>'
            f'<rect x="{x0 + 8}" y="{ny + 8}" width="36" height="36" rx="8" fill="{RED_DEEP}"/>')
    svg.text(SANS, "Now playing, Jamendo", x0 + 52, ny + 22, 10.5, T2)
    svg.text(SANS6, "Lo-fi by the lake", x0 + 52, ny + 39, 12, T1)
    for i, dur in enumerate([.9, 1.2, .75, 1.05]):
        svg.css.append(f".eq{i}{{transform-box:fill-box;transform-origin:center bottom;animation:eq{i} {dur}s {EASE_IO} infinite alternate}}"
                       f"@keyframes eq{i}{{from{{transform:scaleY(.25)}}}}")
        svg.add(f'<rect class="eq{i}" x="{x0 + 18 + i * 5}" y="{ny + 18}" width="3" height="18" rx="1.5" fill="#fff"/>')

    T = 10
    notes = [("Comment from noah", "so calm here"), ("Push notification", "mia liked your vibe"),
             ("New follower", "leo started following you")]
    for i, (title, body) in enumerate(notes):
        t0 = 0.6 + i * 1.6
        anim = svg.keyframes(T, [(0, "opacity:0;transform:translateX(40px)"), (t0, "opacity:0;transform:translateX(40px)"),
                                 (t0 + .9, "opacity:1;transform:translateX(0)"), (9.0, "opacity:1;transform:translateX(0)"),
                                 (9.7, "opacity:0;transform:translateX(0)"), (T, "opacity:0;transform:translateX(40px)")])
        nx, ny2 = sx + 290, sy + 100 + i * 92
        svg.add(f'<g style="animation:{anim}"><rect x="{nx}" y="{ny2}" width="250" height="74" rx="18" fill="#1A1415" '
                f'stroke="#fff" stroke-opacity=".12"/><rect x="{nx + 14}" y="{ny2 + 17}" width="40" height="40" rx="11" fill="{RED_DEEP}"/>'
                + check(nx + 34, ny2 + 37, .9) + svg.tstr(SANS6, title, nx + 66, ny2 + 33, 13.5, T1)
                + svg.tstr(SANS, body, nx + 66, ny2 + 53, 13, T2) + '</g>')


def scene_service(svg, sx, sy):
    T = 11.0
    steps = ["Capture", "Schedule", "Report", "Bill", "Print"]
    xs = [sx + 62 + i * 110 for i in range(5)]
    ty = sy + 80
    times = [0.4, 2.2, 4.0, 5.8, 7.6]
    svg.add(f'<line x1="{xs[0]}" y1="{ty}" x2="{xs[-1]}" y2="{ty}" stroke="#fff" stroke-opacity=".12" stroke-width="3" stroke-linecap="round"/>')
    stops = [(0, "transform:scaleX(0);opacity:1")]
    for i, t in enumerate(times):
        stops.append((t + .7, f"transform:scaleX({i / 4:.3f});opacity:1"))
    stops += [(10.3, "transform:scaleX(1);opacity:1"), (10.9, "transform:scaleX(1);opacity:0"), (T, "transform:scaleX(0);opacity:0")]
    anim = svg.keyframes(T, stops, EASE_IO)
    svg.add(f'<line class="fb" style="animation:{anim};transform-origin:left center" x1="{xs[0]}" y1="{ty}" x2="{xs[-1]}" y2="{ty}" '
            f'stroke="{RED}" stroke-width="3" stroke-linecap="round"/>')
    for x, t, name in zip(xs, times, steps):
        svg.add(f'<circle cx="{x}" cy="{ty}" r="19" fill="#151011" stroke="#fff" stroke-opacity=".18" stroke-width="1.5"/>')
        anim = svg.keyframes(T, [(0, "opacity:0;transform:scale(.4)"), (t + .4, "opacity:0;transform:scale(.4)"),
                                 (t + 1.0, "opacity:1;transform:scale(1)"), (10.3, "opacity:1;transform:scale(1)"),
                                 (10.9, "opacity:0;transform:scale(1)"), (T, "opacity:0;transform:scale(.4)")])
        svg.add(f'<g class="fb" style="animation:{anim}"><circle cx="{x}" cy="{ty}" r="19" fill="{RED}"/>{check(x - 1, ty + 1, 1, ON_LIGHT)}</g>')
        svg.text(SANS5, name, x, ty + 46, 13.5, T2, anchor="middle")

    cx, cy, cw, ch = sx + 30, sy + 168, 504, 270
    svg.add(f'<rect x="{cx}" y="{cy}" width="{cw}" height="{ch}" rx="20" fill="#141011" stroke="#fff" stroke-opacity=".12"/>')
    svg.text(SANS7, "Order 2041", cx + 26, cy + 42, 19, T1)
    svg.text(SANS, "Muster AG, cleaning, 120 m²", cx + 26, cy + 64, 13.5, T2)
    statuses = ["New", "Scheduled", "In progress", "Invoiced", "Ready to sign"]
    for i, status in enumerate(statuses):
        start = times[i] + .4
        if i < 4:
            anim = svg.cycle(T, start, times[i + 1] + .4, dist=8)
        else:
            anim = svg.keyframes(T, [(0, "opacity:0"), (start, "opacity:0"), (start + .6, "opacity:1"),
                                     (10.3, "opacity:1"), (10.9, "opacity:0"), (T, "opacity:0")])
        cls = ' class="alt"' if i < 4 else ""
        tw = SANS6.width(status, 12.5)
        svg.add(f'<g{cls}><g style="animation:{anim}"><rect x="{cx + cw - 52 - tw:.1f}" y="{cy + 24}" width="{tw + 26:.1f}" height="28" rx="14" '
                f'fill="{RED}" fill-opacity=".15" stroke="{RED}" stroke-opacity=".45"/>'
                + svg.tstr(SANS6, status, cx + cw - 39 - tw, cy + 42.5, 12.5, CHIP_TEXT) + '</g></g>')
    fields = [("Phone", "+41 format checked"), ("Slot", "18 Dec, 08:00, no conflict"),
              ("Report", "3.5 h, windows and floors"), ("Total", "CHF 420.00")]
    for i, (k, v) in enumerate(fields):
        fy = cy + 104 + i * 36
        t = times[i] + .6
        anim = svg.keyframes(T, [(0, "opacity:0;transform:translateX(-12px)"), (t, "opacity:0;transform:translateX(-12px)"),
                                 (t + .7, "opacity:1;transform:translateX(0)"), (10.3, "opacity:1;transform:translateX(0)"),
                                 (10.9, "opacity:0;transform:translateX(0)"), (T, "opacity:0;transform:translateX(-12px)")])
        face, size = (SANS7, 16) if k == "Total" else (SANS5, 14.5)
        svg.add(f'<g style="animation:{anim}">' + svg.tstr(SANS5, k, cx + 26, fy, 14, T2)
                + svg.tstr(face, v, cx + 100, fy, size, T1) + '</g>')
    ax, ay = cx + cw - 122, cy + 88
    t = times[4] + .3
    anim = svg.keyframes(T, [(0, "opacity:0;transform:translateY(30px)"), (t, "opacity:0;transform:translateY(30px)"),
                             (t + .9, "opacity:1;transform:translateY(0)"), (10.3, "opacity:1;transform:translateY(0)"),
                             (10.9, "opacity:0;transform:translateY(0)"), (T, "opacity:0;transform:translateY(30px)")])
    lines = "".join(f'<rect x="{ax + 12}" y="{ay + 22 + j * 12}" width="{[60, 72, 50, 66, 40][j]}" height="4" rx="2" fill="#000" fill-opacity=".18"/>'
                    for j in range(5))
    sig = svg.keyframes(T, [(0, "stroke-dashoffset:120"), (t + 1.0, "stroke-dashoffset:120"),
                            (t + 2.0, "stroke-dashoffset:0"), (10.9, "stroke-dashoffset:0"), (T, "stroke-dashoffset:120")], EASE_IO)
    svg.add(f'<g style="animation:{anim}"><rect x="{ax}" y="{ay}" width="96" height="136" rx="6" fill="#F2EEEE"/>{lines}'
            f'<path d="M{ax + 14} {ay + 116} c8 -14 14 4 20 -6 s10 -10 14 2 s12 -8 20 0" fill="none" stroke="{RED_DEEP}" '
            f'stroke-width="2" stroke-linecap="round" stroke-dasharray="120" style="animation:{sig}"/></g>')


def scene_island(svg, sx, sy):
    T = 16.0
    svg.add(f'<rect x="{sx + 20}" y="{sy + 20}" width="524" height="424" rx="18" fill="#0C0A0A" stroke="#fff" stroke-opacity=".12"/>'
            f'<line x1="{sx + 20}" y1="{sy + 58}" x2="{sx + 544}" y2="{sy + 58}" stroke="#fff" stroke-opacity=".08"/>')
    for i in range(3):
        svg.add(f'<circle cx="{sx + 44 + i * 18}" cy="{sy + 39}" r="5.5" fill="#fff" fill-opacity=".16"/>')
    svg.text(MONO, "lost-on-the-island, java", sx + 282, sy + 43.5, 11.5, T3, anchor="middle")
    term = svg.uid("clip")
    svg.defs.append(f'<clipPath id="{term}"><rect x="{sx + 24}" y="{sy + 60}" width="516" height="380"/></clipPath>')
    lines = [
        ("$ ", "java -jar lost-on-the-island.jar", True),
        ("", "You are floating in the sea after the storm.", False),
        ("", "Sharks swim nearby!", False),
        ("> ", "go north", True),
        ("", "A calm beach with white sand.", False),
        ("> ", "take fruit", True),
        ("", "You picked up: fruit", False),
        ("> ", "go north", True),
        ("", "A dense and dark jungle.", False),
        ("> ", "go west", True),
        ("", "A dark and scary cave...", False),
    ]
    x, y, lead, size = sx + 44, sy + 92, 27, 14
    cw = MONO.width("a", size)
    t = 0.6
    moves = []
    svg.add(f'<g clip-path="url(#{term})">')
    for i, (prompt, body, typed) in enumerate(lines):
        ly = y + i * lead
        if typed:
            dur = len(body) * 0.06
            show = t
            anim = svg.keyframes(T, [(0, "opacity:0"), (show, "opacity:0"), (show + .05, "opacity:1"),
                                     (15.2, "opacity:1"), (15.7, "opacity:0"), (T, "opacity:0")])
            cover_w = len(body) * cw + 4
            done = show + .3 + dur
            cover = svg.keyframes(T, [(0, "transform:translateX(0);opacity:1"), (show + .3, "transform:translateX(0);opacity:1"),
                                      (done, f"transform:translateX({cover_w:.1f}px);opacity:1"),
                                      (done + .02, f"transform:translateX({cover_w:.1f}px);opacity:0"),
                                      (T, f"transform:translateX({cover_w:.1f}px);opacity:0")], f"steps({len(body)})")
            pc = RED_SOFT if prompt.startswith(">") else T3
            svg.add(f'<g style="animation:{anim}">' + svg.tstr(MONO5, prompt, x, ly, size, pc)
                    + svg.tstr(MONO5, body, x + len(prompt) * cw, ly, size, T1)
                    + f'<rect x="{x + len(prompt) * cw - 1:.1f}" y="{ly - 16}" width="{cover_w + 2:.1f}" height="22" fill="#0C0A0A" '
                      f'style="animation:{cover}"/></g>')
            t = done + .45
            if body.startswith("go"):
                moves.append(t)
        else:
            anim = svg.keyframes(T, [(0, "opacity:0"), (t, "opacity:0"), (t + .25, "opacity:1"),
                                     (15.2, "opacity:1"), (15.7, "opacity:0"), (T, "opacity:0")])
            color = RED_SOFT if "Sharks" in body else T2
            svg.add(f'<g style="animation:{anim}">' + svg.tstr(MONO, prompt + body, x, ly, size, color) + '</g>')
            t += .35
            if i in (2, 4, 6, 8):
                t += .5
    svg.add('</g>')
    cy = y + len(lines) * lead
    blink = svg.keyframes(1.0, [(0, "opacity:1"), (.5, "opacity:0"), (1.0, "opacity:1")], "steps(1)")
    svg.add(svg.tstr(MONO5, ">", x, cy, size, RED_SOFT)
            + f'<rect x="{x + 2 * cw:.1f}" y="{cy - 14}" width="{cw:.1f}" height="18" fill="{T1}" style="animation:{blink}"/>')

    mx, my, mw, mh = sx + 362, sy + 300, 168, 128
    svg.add(f'<rect x="{mx}" y="{my}" width="{mw}" height="{mh}" rx="16" fill="#151011" stroke="#fff" stroke-opacity=".14"/>')
    svg.text(SANS5, "Map", mx + 14, my + 22, 11.5, T2)
    rooms = {"Sea": (76, 108), "Beach": (76, 80), "Jungle": (76, 52), "Cave": (30, 52), "Mountain": (120, 80)}
    labels = {"Sea": (9, 4, "start"), "Beach": (-9, 4, "end"), "Jungle": (9, 4, "start"),
              "Cave": (0, -10, "middle"), "Mountain": (0, 19, "middle")}
    for a, b in [("Sea", "Beach"), ("Beach", "Jungle"), ("Jungle", "Cave"), ("Beach", "Mountain")]:
        (ax, ay), (bx, by) = rooms[a], rooms[b]
        svg.add(f'<line x1="{mx + ax}" y1="{my + ay}" x2="{mx + bx}" y2="{my + by}" stroke="#fff" stroke-opacity=".2"/>')
    for name, (rx, ry) in rooms.items():
        svg.add(f'<circle cx="{mx + rx}" cy="{my + ry}" r="5" fill="#2E2526" stroke="#fff" stroke-opacity=".3"/>')
        dx, dy, anchor = labels[name]
        svg.text(SANS, name, mx + rx + dx, my + ry + dy, 10, T3, anchor=anchor)
    route = [rooms["Sea"], rooms["Beach"], rooms["Jungle"], rooms["Cave"]]
    stops = [(0, f"transform:translate({route[0][0]}px,{route[0][1]}px)")]
    for (rx, ry), mt in zip(route[1:], moves):
        stops += [(mt - .5, stops[-1][1]), (mt, f"transform:translate({rx}px,{ry}px)")]
    stops += [(15.7, stops[-1][1]), (T, f"transform:translate({route[0][0]}px,{route[0][1]}px)")]
    anim = svg.keyframes(T, stops, EASE_IO)
    svg.add(f'<g transform="translate({mx} {my})"><g style="animation:{anim}"><circle r="11" fill="{SIGNAL}" opacity=".3"/>'
            f'<circle r="5.5" fill="{SIGNAL}"/></g></g>')


def scene_courses(svg, sx, sy):
    T = 10.0
    svg.add(f'<rect x="{sx + 20}" y="{sy + 20}" width="524" height="424" rx="18" fill="#0F0F11" stroke="#fff" stroke-opacity=".12"/>'
            f'<line x1="{sx + 20}" y1="{sy + 58}" x2="{sx + 544}" y2="{sy + 58}" stroke="#fff" stroke-opacity=".08"/>'
            f'<line x1="{sx + 200}" y1="{sy + 58}" x2="{sx + 200}" y2="{sy + 444}" stroke="#fff" stroke-opacity=".08"/>')
    for i in range(3):
        svg.add(f'<circle cx="{sx + 44 + i * 18}" cy="{sy + 39}" r="5.5" fill="#fff" fill-opacity=".16"/>')
    svg.text(MONO, "Postman collection, 8 requests", sx + 330, sy + 43.5, 11.5, T3, anchor="middle")

    requests = [("GET", "/api/courses", "200 OK", ['[', '  {', '    "id": 1,', '    "title": "Java Basics",',
                                                    '    "instructor": "John Doe"', '  }', ']']),
                ("GET", "/api/lessons/course/1", "200 OK", ['[', '  { "id": 1, "topic": "Introduction" },',
                                                              '  { "id": 2, "topic": "Variables" },',
                                                              '  { "id": 3, "topic": "Control Flow" }', ']']),
                ("POST", "/api/lessons", "201 Created", ['{', '  "id": 4,', '  "topic": "Loops",',
                                                           '  "courseId": 1', '}']),
                ("DELETE", "/api/courses/2", "204 No Content", ['', 'Course 2 deleted.',
                                                                  'Its lessons go with it,', 'cascade = ALL.'])]
    sidebar = requests + [("PUT", "/api/courses/1", "", []), ("GET", "/api/lessons", "", [])]
    slot = T / len(requests)
    rx, ry0, rh = sx + 32, sy + 74, 40
    # moving selection behind the active request
    stops = []
    for i in range(len(requests)):
        y = i * rh
        stops += [(i * slot, f"transform:translateY({y}px)"), (i * slot + slot - .5, f"transform:translateY({y}px)")]
    stops.append((T, "transform:translateY(0)"))
    anim = svg.keyframes(T, stops, EASE_IO)
    svg.add(f'<rect x="{rx - 4}" y="{ry0}" width="164" height="{rh - 6}" rx="9" fill="#fff" fill-opacity=".08" '
            f'stroke="#fff" stroke-opacity=".18" style="animation:{anim}"/>')
    for i, (method, path, _, _) in enumerate(sidebar):
        y = ry0 + i * rh + 22
        color = SIGNAL if method == "DELETE" else (T1 if method == "GET" else RED_SOFT)
        svg.text(MONO5, method, rx + 6, y, 10.5, color)
        short = path if len(path) <= 15 else path[:14] + "…"
        svg.text(MONO, short, rx + 56, y, 11, T2)

    px = sx + 220
    for i, (method, path, status, body) in enumerate(requests):
        anim = svg.cycle(T, i * slot, (i + 1) * slot, dist=10)
        cls = "" if i == 0 else ' class="alt"'
        sw = SANS6.width(status, 12)
        parts = [f'<rect x="{px}" y="{sy + 74}" width="304" height="34" rx="9" fill="#fff" fill-opacity=".05" stroke="#fff" stroke-opacity=".1"/>',
                 svg.tstr(MONO5, method, px + 12, sy + 96, 12, SIGNAL if method == "DELETE" else T1),
                 svg.tstr(MONO, path, px + 12 + MONO5.width(method + " ", 12), sy + 96, 12, T2),
                 f'<rect x="{px}" y="{sy + 122}" width="{sw + 22:.1f}" height="26" rx="13" fill="#fff" fill-opacity=".1"/>',
                 svg.tstr(SANS6, status, px + 11, sy + 139.5, 12, T1)]
        for j, line in enumerate(body):
            color = T2 if line.strip() in "[]{}" or not line.startswith(" ") else "#D2D2D7"
            parts.append(svg.tstr(MONO, line, px + 2, sy + 176 + j * 21, 12, color))
        svg.add(f'<g{cls}><g style="animation:{anim}">' + "".join(parts) + '</g></g>')

    # data model: one course has many lessons
    by = sy + 344
    svg.add(f'<line x1="{px}" y1="{by - 14}" x2="{px + 304}" y2="{by - 14}" stroke="#fff" stroke-opacity=".08"/>')
    for bx, name, fields in [(px, "Course", "id, title, instructor"), (px + 172, "Lesson", "id, topic, content")]:
        svg.add(f'<rect x="{bx}" y="{by}" width="132" height="70" rx="12" fill="{NODE}" stroke="#fff" stroke-opacity=".16"/>')
        svg.text(MONO5, name, bx + 14, by + 26, 13, T1)
        svg.text(SANS, fields, bx + 14, by + 48, 11, T2)
    svg.add(f'<path d="M{px + 132} {by + 35} H{px + 172}" stroke="{RED}" stroke-opacity=".6" stroke-width="1.5"/>')
    svg.text(MONO, "1", px + 137, by + 30, 11, T2)
    svg.text(MONO, "n", px + 162, by + 30, 11, T2)
    svg.text(MONO, "@OneToMany, @JsonIgnore on the way back", px, by + 92, 10.5, T3)
    svg.text(SANS, "Spring Boot on H2", rx + 2, sy + 418, 11.5, T3)


SCENES = {"relay": scene_relay, "bidrush": scene_bidrush, "vibecheck": scene_vibecheck,
          "service-auftrag": scene_service, "onlinecourses": scene_courses, "lost-on-the-island": scene_island}


def project(p, index):
    W, H = 1200, 560
    svg = Svg(W, H, f'{p["title"]}. {p["tagline"]} {p["text"]} Built with {", ".join(p["stack"])}.')
    card(svg, 0, 0, W, H, 34)
    visual_right = index % 2 == 0
    sx, sy = (600 if visual_right else 36), 48
    tx = 64 if visual_right else 668

    svg.add(f'<g class="in"{delay(.35)}>')
    svg.add(f'<rect x="{sx}" y="{sy}" width="564" height="464" rx="24" fill="url(#stagefill)" stroke="#fff" stroke-opacity=".08"/>'
            f'<rect x="{sx}" y="{sy}" width="564" height="464" rx="24" fill="url(#dots)"/>')
    svg.css.append(f".br{{animation:br 7s {EASE_IO} infinite alternate}}@keyframes br{{from{{opacity:.35}}}}")
    svg.add(f'<ellipse class="br" cx="{sx + 282}" cy="{sy + 300}" rx="300" ry="190" fill="url(#glow)" opacity=".55"/>')
    SCENES[p["slug"]](svg, sx, sy)
    svg.add('</g>')
    svg.text(SANS, "Illustration of how it works, not a screenshot", sx + 282, 538, 12, T3, anchor="middle")

    svg.add(f'<g class="in"{delay(.1)}>')
    x = tx
    for tag in p["tags"]:
        x += pill(svg, x, 72, tag, dot=(tag == "In progress"), size=13.5, h=32) + 10
    size = 62
    width = SANS7.width(p["title"], size, -0.03)
    if width > 468:
        size = size * 468 / width
    svg.text(SANS7, p["title"], tx, 172, size, T1, track=-0.03)
    svg.add('</g>')
    svg.add(f'<g class="in"{delay(.22)}>')
    svg.masked(SANS6, p["tagline"], tx, 214, 23, f'<rect x="{tx}" y="190" width="480" height="34" fill="url(#h2grad)"/>', track=-0.01)
    svg.para(SANS, p["text"], tx, 262, 17.5, T2, 466, 27.5)
    svg.add('</g>')
    svg.add(f'<g class="in"{delay(.34)}>')
    x, y = tx, 404
    for item in p["stack"]:
        w = MONO.width(item, 12.5) + 24
        if x + w > tx + 470:
            x, y = tx, y + 38
        svg.add(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="28" rx="8" fill="#fff" fill-opacity=".04" stroke="#fff" stroke-opacity=".1"/>')
        svg.text(MONO, item, x + 12, y + 18.5, 12.5, "#D2D2D7")
        x += w + 8
    svg.text(SANS5, p["url"], tx, 512, 14.5, RED_SOFT)
    svg.add('</g>')
    return svg.save(f'project-{p["slug"]}.svg')


# ------------------------------------------------------------------- also built
def also_built(p):
    W, H = 1200, 200
    svg = Svg(W, H, f'Also built: {p["title"]}. {p["tagline"]} Built with {", ".join(p["stack"])}.')
    card(svg, 0, 0, W, H, 30)
    svg.add(f'<g class="in"{delay(.1)}>')
    svg.text(SANS5, "Also built", 64, 62, 15.5, T2)
    svg.text(SANS7, p["title"], 64, 112, 36, T1, track=-0.025)
    svg.text(SANS, p["tagline"] + " A text adventure in Java with rooms, items and animals.", 64, 148, 17, T2)
    x = 760
    for item in p["stack"]:
        w = MONO.width(item, 12.5) + 24
        svg.add(f'<rect x="{x:.1f}" y="84" width="{w:.1f}" height="28" rx="8" fill="#fff" fill-opacity=".04" stroke="#fff" stroke-opacity=".1"/>')
        svg.text(MONO, item, x + 12, 102.5, 12.5, "#D2D2D7")
        x += w + 8
    svg.text(SANS5, p["url"], 760, 146, 14.5, RED_SOFT)
    svg.add('</g>')
    return svg.save(f'also-{p["slug"]}.svg')


# ------------------------------------------------------------------- toolkit
def toolkit():
    W, H = 1200, 600
    label = "Toolkit. " + ". ".join(f'{k}: {", ".join(n for n, _ in v)}' for k, v in TOOLKIT) + "."
    svg = Svg(W, H, label)
    card(svg, 0, 0, W, H, 34)
    svg.add('<ellipse cx="1100" cy="40" rx="360" ry="200" fill="url(#glow)" opacity=".3"/>')
    svg.add(f'<g class="in"{delay(.1)}>')
    svg.text(SANS7, "Toolkit", 64, 112, 52, T1, track=-0.03)
    svg.text(SANS, "What I reach for, and the modules where I used it.", 64, 150, 19, T2)
    svg.add('</g>')
    cw = (W - 128) / 5
    for i, (group, items) in enumerate(TOOLKIT):
        x = 64 + i * cw
        svg.add(f'<g class="in"{delay(.25 + i * .1)}>')
        svg.add(f'<line x1="{x:.1f}" y1="196" x2="{x + cw - 28:.1f}" y2="196" stroke="#fff" stroke-opacity=".1"/>')
        svg.text(SANS5, group, x, 230, 15, T2)
        for j, (name, where) in enumerate(items):
            yy = 272 + j * 46
            svg.text(SANS6, name, x, yy, 17.5, T1)
            if where:
                svg.text(MONO, where, x, yy + 18, 11.5, RED_SOFT)
        svg.add('</g>')
    svg.add(f'<line x1="64" y1="{H - 74}" x2="{W - 64}" y2="{H - 74}" stroke="#fff" stroke-opacity=".08"/>')
    svg.text(SANS, "Images drawn as SVG, rebuilt every morning by a GitHub Action.", 64, H - 38, 14.5, T3)
    svg.text(SANS, "github.com/SarinhaCoxinhaBR", W - 64, H - 38, 14.5, T3, anchor="end")
    return svg.save("toolkit.svg")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        os.remove(os.path.join(OUT, old))
    repo, when = latest_push()
    sizes = {"hero.svg": hero(), "bento.svg": bento(repo, when)}
    for i, p in enumerate(PROJECTS):
        sizes[f'project-{p["slug"]}.svg'] = project(p, i)
    for p in ALSO_BUILT:
        sizes[f'also-{p["slug"]}.svg'] = also_built(p)
    sizes["toolkit.svg"] = toolkit()
    for name, size in sizes.items():
        print(f"{name:34} {size / 1024:6.1f} KB")
