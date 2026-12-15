"""Build the profile images in ../assets.

The profile looks like a gallery wall: the header is lit by a spotlight and every
project hangs as a museum label. All text is shaped with HarfBuzz and turned into
outlines, so the SVGs need no web fonts and look the same everywhere.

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

# Colours: near-black wall, warm greys, dark red accent.
C = dict(wall="#0F0C0C", plate="#151111", edge="#2A1F20", light="#3A2224",
         ink="#F1EAE9", body="#CDC4C3", meta="#9A8E8D", rule="#2F2525",
         accent="#C88B90", dot="#A1323F")


# ------------------------------------------------------------------- content

ABOUT = [
    "I build software from the database to the screen: REST APIs in Spring Boot, "
    "web front ends in React and Next.js, mobile apps in React Native, and the "
    "Docker setup that runs it all.",
    "Most of these works come from my apprenticeship. Each one taught me one hard "
    "problem: bids that arrive at the same moment, messages that must never get "
    "lost, or an old PHP app that needed a new front end.",
]

WORKS = [
    dict(slug="relay", title="Relay", year="2026", status="In progress",
         medium="Java 21, Spring Boot 3, RabbitMQ 3.13, PostgreSQL 16, Docker Compose",
         size="4 services in one internal network",
         credit="Module M321, distributed systems, class project",
         url="github.com/SarinhaCoxinhaBR/it3b-m321",
         text="A chat system built from small services instead of one big app. Every message "
              "goes to RabbitMQ first. A batch writer saves up to 500 messages in one transaction, "
              "and everyone in the room gets the message live over Server-Sent Events. Missed "
              "messages are replayed with Last-Event-ID."),
    dict(slug="bidrush", title="BidRush", year="2026",
         medium="Java 21, Spring Boot 3.3, Spring Security, JWT, WebSocket with STOMP, H2",
         size="Real-time bidding for many users at once",
         credit="Module M223, built in a team of two",
         url="github.com/StephanieHartmann/bidrush",
         text="A live auction platform. Users sign in with a JWT, place bids and see every new "
              "price the moment it happens, pushed over STOMP. When two people bid at the same "
              "time, optimistic locking with @Version makes sure one bid wins cleanly and "
              "nothing gets overwritten."),
    dict(slug="vibecheck", title="VibeCheck", year="2026",
         medium="React Native, Expo SDK 54, Firebase Auth, Cloud Firestore, Jamendo API",
         size="9 screens, camera and GPS",
         credit="Module M335, built in a team of two",
         url="github.com/StephanieHartmann/vibecheckApp",
         text="A social app for sharing a mood, not just a picture. A post combines a photo "
              "from the camera, a vibe tag, the current location and a song from the Jamendo "
              "music API. The feed has comments, search, user profiles and push notifications."),
    dict(slug="service-auftrag", title="Service Auftrag", year="2026",
         medium="Next.js, React 19, TypeScript, Tailwind CSS 4, PHP, Supabase",
         size="5 steps from order to invoice",
         credit="Team project, migration from legacy PHP",
         url="github.com/StephanieHartmann/Cleaning_Service",
         text="Order management for a service company, rebuilt from one PHP app into a separate "
              "front end and API. It covers the whole order: capture, scheduling with a "
              "conflict check, work reports with hours, billing and an A4 sheet ready to sign. "
              "Forms check Swiss phone numbers before anything is saved."),
    dict(slug="lost-on-the-island", title="Lost on the Island", year="2025",
         medium="Java, Maven, command line",
         size="5 rooms, about 900 lines of Java",
         credit="Object-oriented programming, team project",
         url="github.com/StephanieHartmann/LostOnTheIslandGame",
         text="A text adventure for the terminal. After a storm you wash up in the sea and "
              "move between beach, jungle, cave and mountain by typing commands. Rooms, items, "
              "animals and the player are separate classes, and the game checks for victory "
              "and defeat after every move."),
]

MATERIALS = [
    ("Languages", ["Java", "JavaScript", "TypeScript", "PHP", "SQL", "Python"]),
    ("Frameworks", ["Spring Boot", "Spring Security", "React", "Next.js", "React Native", "Expo"]),
    ("Data", ["PostgreSQL", "MySQL", "H2", "Supabase", "Firebase"]),
    ("Infrastructure", ["Docker", "Docker Compose", "RabbitMQ", "Git", "GitHub"]),
    ("Practice", ["Automated tests", "Testcontainers", "Postman", "Web security", "Documentation"]),
]


# ------------------------------------------------------------------- latest push

def latest_push():
    """Most recently pushed public repo of the user (not this profile repo).

    Falls back to the last saved value when the GitHub API cannot be reached."""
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
    except Exception as error:  # offline or rate limited: keep the saved value
        print("GitHub API not reachable, keeping saved value:", error)
    with open(STATE, "w") as f:
        json.dump(saved, f, indent=2)
        f.write("\n")
    day = datetime.date.fromisoformat(saved["date"])
    when = f"{day.day} {day.strftime('%B')}"
    if day.year != datetime.date.today().year:
        when += f" {day.year}"
    return f'{saved["repo"]}, {when}'


# ------------------------------------------------------------------- type setting

class Face:
    def __init__(self, file, key, **variations):
        face = hb.Face(hb.Blob.from_file_path(os.path.join(FONTS, file)))
        self.font = hb.Font(face)
        self.font.set_variations(variations)
        self.upm = face.upem
        self.key = key

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, {"kern": True, "liga": True})
        return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def width(self, text, size, track=0.0):
        glyphs = self.shape(text)
        return sum(a for _, a, _, _ in glyphs) * size / self.upm + track * size * (len(glyphs) - 1)

    def outline(self, gid):
        pen = SVGPathPen(None, ntos=lambda v: f"{v:.0f}")
        self.font.draw_glyph_with_pen(gid, TransformPen(pen, (1, 0, 0, -1, 0, 0)))
        return pen.getCommands()


DISPLAY = Face("Newsreader.ttf", "d", wght=280, opsz=72)
TITLE = Face("Newsreader-Italic.ttf", "t", wght=340, opsz=72)
SERIF = Face("Newsreader.ttf", "s", wght=340, opsz=72)
SANS = Face("SchibstedGrotesk.ttf", "g", wght=400)
SANS_M = Face("SchibstedGrotesk.ttf", "k", wght=520)


class Svg:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.defs = {}
        self.parts = []

    def add(self, s):
        self.parts.append(s)

    def group(self, cls, delay):
        """Open an animated group. Close it with end()."""
        self.add(f'<g class="{cls}" style="animation-delay:{delay:.2f}s">')

    def end(self):
        self.add("</g>")

    def text(self, face, txt, x, y, size, color, anchor="start", track=0.0):
        """Draw one line of text as outlines. Returns the line width."""
        w = face.width(txt, size, track)
        if anchor == "end":
            x -= w
        elif anchor == "middle":
            x -= w / 2
        s = size / face.upm
        uses = []
        for gid, adv, xo, yo in face.shape(txt):
            key = f"{face.key}{gid}"
            if key not in self.defs:
                self.defs[key] = face.outline(gid)
            if self.defs[key]:
                uses.append(f'<use href="#{key}" x="{(x + xo * s) / s:.1f}" y="{(y - yo * s) / s:.1f}"/>')
            x += adv * s + track * size
        self.add(f'<g fill="{color}" transform="scale({s:.5f})">{"".join(uses)}</g>')
        return w

    def para(self, face, txt, x, y, size, color, width, lead):
        """Wrapped paragraph. Returns the baseline of the last line."""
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
            self.text(face, line, x, y + i * lead, size, color)
        return y + (len(lines) - 1) * lead

    def hline(self, x1, x2, y, delay):
        """Rule that draws itself from left to right."""
        self.add(f'<line class="draw-x" style="animation-delay:{delay:.2f}s" x1="{x1}" y1="{y}" '
                 f'x2="{x2}" y2="{y}" stroke="{C["rule"]}" stroke-width="1.2"/>')

    def vline(self, x, y1, y2, delay):
        """Divider that draws itself from top to bottom."""
        self.add(f'<line class="draw-y" style="animation-delay:{delay:.2f}s" x1="{x}" y1="{y1}" '
                 f'x2="{x}" y2="{y2}" stroke="{C["rule"]}" stroke-width="1.2"/>')

    def live_dot(self, x, y):
        """Dark red dot with a slow pulse: marks work in progress."""
        self.add(f'<circle class="halo" cx="{x}" cy="{y}" r="5.5" fill="{C["dot"]}"/>'
                 f'<circle cx="{x}" cy="{y}" r="5.5" fill="{C["dot"]}"/>')

    def save(self, name, extra_defs="", style=""):
        glyphs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items() if d)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{self.label}">'
               f'<title>{self.label}</title><style>{MOTION}{style}</style>'
               f'<defs>{glyphs}{GRAIN}{extra_defs}</defs>{"".join(self.parts)}</svg>')
        with open(os.path.join(OUT, name), "w") as f:
            f.write(svg)


# Motion: lines draw themselves, content fades in after them, live dots pulse.
# Everything ends in its normal state, so viewers without animation see the full page.
MOTION = (
    ".fade{animation:fade .9s cubic-bezier(.2,.7,.2,1) both}"
    ".draw-x,.draw-y{transform-box:fill-box;animation:draw 1.1s cubic-bezier(.6,0,.2,1) both}"
    ".draw-x{transform-origin:left center}.draw-y{transform-origin:center top}"
    ".halo{transform-box:fill-box;transform-origin:center;animation:pulse 2.8s cubic-bezier(.2,.6,.3,1) 1.5s infinite both}"
    "@keyframes fade{from{opacity:0}}"
    "@keyframes draw{from{transform:scale(0)}}"
    ".draw-x{animation-name:draw-x}.draw-y{animation-name:draw-y}"
    "@keyframes draw-x{from{transform:scaleX(0)}}"
    "@keyframes draw-y{from{transform:scaleY(0)}}"
    "@keyframes pulse{0%{transform:scale(1);opacity:.6}80%,100%{transform:scale(3.4);opacity:0}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}.halo{opacity:0}}"
)

GRAIN = ('<filter id="grain" x="0" y="0" width="100%" height="100%">'
         '<feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>'
         '<feColorMatrix type="saturate" values="0"/></filter>')

W = 1200
L, R = 88, 1112


def plate(svg, h, fill):
    svg.add(f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{h - 1.5}" rx="20" fill="{fill}" stroke="{C["edge"]}" stroke-width="1.5"/>')


def grain(svg, h):
    svg.add(f'<rect x="1" y="1" width="{W - 2}" height="{h - 2}" rx="20" filter="url(#grain)" opacity=".07"/>')


# ------------------------------------------------------------------- header

def header(latest):
    H = 820
    svg = Svg(W, H, "Sarah. Application developer in training, Informatiker EFZ. Portfolio 2025 to 2026.")
    plate(svg, H, C["wall"])
    # spotlight: switches on with a flicker, then drifts slowly like a stage light
    svg.add('<g clip-path="url(#plate)"><g class="light"><g class="drift">'
            f'<rect x="-300" y="0" width="{W + 600}" height="{H}" fill="url(#spot)"/></g></g></g>')
    grain(svg, H)

    svg.group("fade", 0.2)
    svg.text(SANS, "SarinhaCoxinhaBR", L, 92, 16, C["meta"])
    svg.text(SANS, "Portfolio, 2025–2026", R, 92, 16, C["meta"], anchor="end")
    svg.end()

    svg.group("rise", 0.5)
    svg.text(DISPLAY, "Sarah", L - 8, 318, 210, C["ink"], track=-0.015)
    svg.end()
    svg.group("fade", 0.9)
    svg.text(TITLE, "Application developer in training", L, 384, 36, C["body"])
    svg.text(SANS, "Informatiker EFZ, Applikationsentwicklung", L, 424, 18, C["meta"])
    svg.end()

    x2 = 668
    svg.group("fade", 1.1)
    y = svg.para(SANS, ABOUT[0], x2, 176, 19, C["body"], R - x2, 30)
    svg.para(SANS, ABOUT[1], x2, y + 46, 19, C["body"], R - x2, 30)
    svg.end()

    svg.hline(L, R, 500, 1.3)
    cols = [("Focus", "Full-stack and mobile development"),
            ("Languages", "German, English, Portuguese"),
            ("Currently", "Distributed systems, module M321"),
            ("Latest push", latest)]
    cw = (R - L) / 4
    for i, (k, v) in enumerate(cols):
        x = L + i * cw
        svg.group("fade", 1.7 + i * 0.12)
        svg.text(SANS_M, k, x, 540, 14.5, C["meta"])
        svg.para(SANS, v, x, 568, 17.5, C["body"], cw - 36, 26)
        svg.end()
        if k == "Currently":
            svg.live_dot(x + SANS_M.width(k, 14.5) + 14, 535)

    svg.hline(L, R, 660, 2.0)
    svg.group("fade", 2.4)
    svg.text(TITLE, "Selected works", L, 752, 58, C["ink"])
    svg.text(SANS, "Five projects, newest first", R, 752, 17, C["meta"], anchor="end")
    svg.end()

    defs = (f'<clipPath id="plate"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20"/></clipPath>'
            '<radialGradient id="spot" cx="300" cy="-60" r="760" gradientUnits="userSpaceOnUse" '
            'gradientTransform="translate(300 -60) scale(1.25 1) translate(-300 60)">'
            f'<stop offset="0" stop-color="{C["light"]}"/><stop offset=".55" stop-color="{C["light"]}" stop-opacity=".35"/>'
            f'<stop offset="1" stop-color="{C["wall"]}" stop-opacity="0"/></radialGradient>')
    style = (".light{animation:on 1.8s cubic-bezier(.3,.6,.2,1) both}"
             ".drift{animation:drift 14s ease-in-out 2s infinite alternate}"
             ".rise{animation:rise 1.4s cubic-bezier(.2,.7,.2,1) both}"
             "@keyframes on{0%{opacity:0}30%{opacity:.7}38%{opacity:.15}48%{opacity:.8}56%{opacity:.4}100%{opacity:1}}"
             "@keyframes drift{from{transform:translateX(0)}to{transform:translateX(300px)}}"
             "@keyframes rise{from{opacity:0;transform:translateY(14px)}}")
    svg.save("header.svg", defs, style)


# ------------------------------------------------------------------- work labels

def work(w, index):
    H = 400
    t0 = 0.3 + index * 0.25  # labels light up one after another down the page
    svg = Svg(W, H, f'{w["title"]}, {w["year"]}. {w["medium"]}. {w["size"]}. {w["credit"]}. {w["text"]}')
    plate(svg, H, C["plate"])
    grain(svg, H)

    if w.get("status"):
        svg.live_dot(L + 5.5, 76)
        svg.group("fade", t0)
        svg.text(SANS_M, w["status"], L + 22, 81, 15, C["accent"])
        svg.end()

    size = 54
    full = TITLE.width(w["title"], size) + SERIF.width(f', {w["year"]}', size)
    if full > 440:  # long titles shrink so they stay left of the divider
        size = size * 440 / full
    svg.group("fade", t0)
    tw = svg.text(TITLE, w["title"], L, 140, size, C["ink"])
    svg.text(SERIF, f', {w["year"]}', L + tw, 140, size, C["meta"])
    svg.end()

    svg.group("fade", t0 + 0.35)
    y = svg.para(SANS, w["medium"], L, 196, 17.5, C["body"], 420, 27)
    y = svg.para(SANS, w["size"], L, y + 34, 16, C["meta"], 420, 25)
    svg.para(SANS, w["credit"], L, y + 25, 16, C["meta"], 420, 25)
    svg.end()

    svg.vline(560, 66, H - 66, t0 + 0.15)
    x2 = 604
    svg.group("fade", t0 + 0.6)
    svg.para(SANS, w["text"], x2, 120, 19.5, C["body"], R - x2, 31)
    svg.end()
    svg.group("fade", t0 + 0.9)
    svg.text(SANS, w["url"], x2, H - 62, 15.5, C["accent"])
    svg.end()
    svg.save(f'work-{w["slug"]}.svg')


# ------------------------------------------------------------------- materials

def materials():
    H = 520
    label = "Materials and methods. " + ". ".join(f'{k}: {", ".join(v)}' for k, v in MATERIALS) + "."
    svg = Svg(W, H, label)
    plate(svg, H, C["plate"])
    grain(svg, H)
    svg.group("fade", 0.2)
    svg.text(TITLE, "Materials and methods", L, 128, 58, C["ink"])
    svg.text(SANS, "What I work with", R, 128, 17, C["meta"], anchor="end")
    svg.end()
    svg.hline(L, R, 172, 0.4)
    cw = (R - L) / 5
    for i, (k, items) in enumerate(MATERIALS):
        x = L + i * cw
        svg.group("fade", 0.8 + i * 0.12)
        svg.text(SANS_M, k, x, 214, 14.5, C["meta"])
        for j, item in enumerate(items):
            svg.text(SANS, item, x, 254 + j * 31, 18.5, C["body"])
        svg.end()
    svg.group("fade", 1.6)
    svg.text(SANS, "Set in Newsreader and Schibsted Grotesk. Rebuilt every day by a GitHub Action.",
             L, H - 52, 14, C["meta"])
    svg.end()
    svg.save("materials.svg")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    header(latest_push())
    for i, w in enumerate(WORKS):
        work(w, i)
    materials()
    print("Built", len(os.listdir(OUT)), "images")
