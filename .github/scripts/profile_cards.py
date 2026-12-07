"""Draw every image on the profile README, in a dark and a light version.

    python profile_cards.py            activity, commit and language cards from live GitHub data, into ./output
    python profile_cards.py --sample   the same cards from sample data, for a local preview
    python profile_cards.py --assets   hero, work card and contact tiles, into ./assets

The README picks each version with <picture> and prefers-color-scheme. Images
on GitHub cannot load web fonts, so Playfair Display and Montserrat are embedded
in every SVG from .github/fonts (Latin subsets, SIL Open Font License).

To change the hero, the projects or the links, edit the constants below and
run --assets from the repository root.
"""

import base64
import datetime
import html
import json
import os
import re
import sys
import urllib.request

NAME = "Akshay Biju"
ROLE = "Software developer at MINTS GLOBAL"
DEGREE = "B.Tech, Computer Science"
NOW = ["Classio"]
FOCUS = ["ERP systems", "SOC automation", "AI features"]
COMPLETED = ["ERP System", "Shield Desk"]
# (file name, label, icon in assets/icons)
CONTACT = [
    ("email", "Email", "mail"),
    ("linkedin", "LinkedIn", "linkedin"),
    ("behance", "Behance", "behance"),
    ("youtube", "YouTube", "youtube"),
    ("instagram", "Instagram", "instagram"),
    ("discord", "Discord", "discord"),
]

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FONTS = os.path.join(ROOT, ".github", "fonts")
OUT = "output"
W = 880
PAD = 32
SERIF = "'Playfair Display',Georgia,serif"
SANS = "Montserrat,-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"

# One neutral ramp per GitHub theme. The accent is GitHub's own contribution
# green and marks one thing per card: the busiest month, the lead language,
# the projects in progress.
THEMES = {
    "dark": {
        "text": "#e6edf3",
        "secondary": "#b1bac4",
        "muted": "#8b949e",
        "hairline": "rgba(230,237,243,0.1)",
        "grid": "rgba(230,237,243,0.06)",
        "bar": "#30363d",
        "fill": "#6e7681",
        "accent": "#3fb950",
        "ring": "rgba(63,185,80,0.24)",
        "canvas": "#0d1117",
    },
    "light": {
        "text": "#1f2328",
        "secondary": "#424a53",
        "muted": "#59636e",
        "hairline": "rgba(31,35,40,0.1)",
        "grid": "rgba(31,35,40,0.06)",
        "bar": "#d1d9e0",
        "fill": "#8c959f",
        "accent": "#1a7f37",
        "ring": "rgba(26,127,55,0.2)",
        "canvas": "#ffffff",
    },
}

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      totalCommitContributions
      totalIssueContributions
      totalPullRequestContributions
      totalPullRequestReviewContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      nodes {
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def load(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={
            "Authorization": "bearer " + token,
            "Content-Type": "application/json",
            "User-Agent": "profile-readme-cards",
        },
    )
    data = json.load(urllib.request.urlopen(req, timeout=60))
    user = (data.get("data") or {}).get("user")
    if not user:
        raise SystemExit("GitHub API returned no user data: " + json.dumps(data)[:400])
    return user


def load_commits(login, token, count=6):
    """The latest commits authored by login in public repositories, newest first.

    Commit search sees only public repositories and commits whose email is linked
    to the account; private work shows in the activity card's Private figure.
    """
    req = urllib.request.Request(
        f"https://api.github.com/search/commits?q=author:{login}&sort=author-date&order=desc&per_page=30",
        headers={
            "Authorization": "bearer " + token,
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-readme-cards",
        },
    )
    items = json.load(urllib.request.urlopen(req, timeout=60)).get("items") or []
    commits, seen = [], set()
    for item in items:
        # The same commit also appears in every fork that contains it.
        if item["sha"] in seen:
            continue
        seen.add(item["sha"])
        commits.append(
            {
                "date": item["commit"]["author"]["date"],
                "repo": item["repository"]["full_name"],
                "sha": item["sha"][:7],
                "message": (item["commit"]["message"].strip().splitlines() or [""])[0],
            }
        )
    return commits[:count]


def font_face(family, weight, file):
    with open(os.path.join(FONTS, file), "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f"@font-face{{font-family:'{family}';font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


FACES = {
    "serif": lambda: font_face("Playfair Display", 500, "playfair-500.woff2"),
    "sans": lambda: font_face("Montserrat", 400, "montserrat-400.woff2"),
    "sans500": lambda: font_face("Montserrat", 500, "montserrat-500.woff2"),
}


MOTION = (
    "@keyframes rise{from{opacity:0;transform:translateY(10px)}}"
    "@keyframes fade{from{opacity:0}}"
    "@keyframes grow{from{transform:scale(1,0)}}"
    "@keyframes growx{from{transform:scale(0,1)}}"
    "@keyframes type{from{clip-path:inset(0 100% 0 0)}}"
    "@keyframes draw{from{stroke-dashoffset:1}}"
    "@keyframes pulse{0%{opacity:.7;transform:scale(1)}80%,100%{opacity:0;transform:scale(3.2)}}"
    ".rise{animation:rise .8s cubic-bezier(.2,.7,.2,1) backwards}"
    ".fade{animation:fade 1s ease-out backwards}"
    ".grow{transform-box:fill-box;transform-origin:50% 100%;animation:grow .9s cubic-bezier(.2,.7,.2,1) backwards}"
    ".growx{transform-box:fill-box;transform-origin:0 50%;animation:growx 1.1s cubic-bezier(.2,.7,.2,1) backwards}"
    ".draw{stroke-dasharray:1;animation:draw 1.2s cubic-bezier(.4,0,.2,1) backwards}"
    ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.4s ease-out infinite}"
    "@keyframes signal{0%{stroke-dashoffset:.06;opacity:0}8%,88%{opacity:1}100%{stroke-dashoffset:-1;opacity:0}}"
    "@keyframes blink{0%,100%{opacity:.25}50%{opacity:1}}"
    "@keyframes breathe{0%,100%{opacity:.55;transform:scale(.92)}50%{opacity:1;transform:scale(1.08)}}"
    "@keyframes shimmer{from{transform:translateX(-120px)}to{transform:translateX(380px)}}"
    "@keyframes cycle{0%,28%{transform:translateY(0)}33%,61%{transform:translateY(-20px)}66%,94%{transform:translateY(-40px)}100%{transform:translateY(-60px)}}"
    ".signal{stroke-dasharray:.06 2;animation:signal 3.2s cubic-bezier(.45,0,.55,1) infinite}"
    ".blink{animation:blink 3.2s ease-in-out infinite backwards}"
    ".breathe{transform-box:fill-box;transform-origin:center;animation:breathe 6s ease-in-out infinite}"
    ".shimmer{animation:shimmer 2.6s cubic-bezier(.45,0,.55,1) infinite backwards}"
    ".cycle{animation:cycle 9s cubic-bezier(.7,0,.3,1) infinite}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def anim(cls, delay=0.0):
    """Class and start time for one of the MOTION animations."""
    return f' class="{cls}" style="animation-delay:{delay:.2f}s"'


def pulse(cx, cy, r, t, delay=0.0):
    """A ring that ripples out from a live dot; invisible without motion."""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{t["accent"]}" opacity="0"{anim("pulse", delay)}/>'


def frame(w, h, t, title, faces, border=True):
    style = "".join(FACES[f]() for f in faces) + MOTION
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t">',
        f'<title id="t">{html.escape(title)}</title>',
        f"<defs><style>{style}</style></defs>",
    ]
    if border:
        o.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["hairline"]}"/>')
    return o


def text(x, y, value, t, *, size=13, color="secondary", family=SANS, weight=400, anchor="start", spacing=0, attrs=""):
    track = f' letter-spacing="{spacing}"' if spacing else ""
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
        f'fill="{t[color]}" text-anchor="{anchor}"{track}{attrs}>{html.escape(str(value))}</text>'
    )


# ---- Cards from live data --------------------------------------------------


def nice_top(v):
    """Round the axis top up to a clean step, so gridlines land on round numbers."""
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000):
        if step * 4 >= v:
            return step * 4, step
    return v, v / 4


def activity_card(col, t, today):
    cal = col["contributionCalendar"]
    months = {}
    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            key = day["date"][:7]
            months[key] = months.get(key, 0) + day["contributionCount"]
    keys = sorted(months)[-12:]
    vals = [months[k] for k in keys]
    dates = [datetime.date.fromisoformat(k + "-01") for k in keys]
    peak = vals.index(max(vals)) if vals and max(vals) > 0 else -1

    figures = [
        ("Commits", col["totalCommitContributions"]),
        ("Pull requests", col["totalPullRequestContributions"]),
        ("Code reviews", col["totalPullRequestReviewContributions"]),
        ("Issues", col["totalIssueContributions"]),
    ]
    if col["restrictedContributionsCount"]:
        figures.append(("Private", col["restrictedContributionsCount"]))

    H = 400
    o = frame(W, H, t, f"{cal['totalContributions']:,} contributions in the last 12 months, by month", ["serif", "sans", "sans500"])

    # Header: the total on the left, the busiest month on the right.
    o.append(text(PAD, 44, f"Last 12 months · updated {today.day} {today:%b %Y}", t, size=12, color="muted", attrs=anim("fade")))
    o.append(
        f'<text x="{PAD}" y="84" fill="{t["text"]}"{anim("rise", 0.1)}>'
        f'<tspan font-family="{SERIF}" font-size="36" font-weight="500">{cal["totalContributions"]:,}</tspan>'
        f'<tspan font-family="{SANS}" font-size="14" fill="{t["secondary"]}" dx="10">contributions</tspan></text>'
    )
    if peak >= 0:
        o.append(text(W - PAD, 44, "Busiest month", t, size=12, color="muted", anchor="end", attrs=anim("fade", 0.2)))
        o.append(text(W - PAD, 80, f"{dates[peak]:%B %Y} · {vals[peak]:,}", t, size=20, color="text", family=SERIF, weight=500, anchor="end", attrs=anim("rise", 0.2)))

    # Chart: muted grid, neutral bars, the busiest month in the accent.
    left, right, top, bottom = PAD + 40, W - PAD, 120, 280
    top_val, step = nice_top(max(vals) if vals else 0)
    for i in range(5):
        y = bottom - (bottom - top) * i / 4
        o.append(f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{t["grid"]}"/>')
        o.append(text(left - 12, y + 4, f"{int(step * i):,}", t, size=11, color="muted", anchor="end"))

    slot = (right - left) / max(1, len(vals))
    bw = slot * 0.6
    for i, (v, d) in enumerate(zip(vals, dates)):
        cx = left + slot * i + slot / 2
        h = max(2.0, (bottom - top) * v / top_val) if top_val else 2.0
        color = t["accent"] if i == peak else t["bar"]
        if i == peak:
            o.append(pulse(f"{cx:.1f}", f"{bottom - h - 12:.1f}", 3, t, 1.6))
            o.append(f'<circle cx="{cx:.1f}" cy="{bottom - h - 12:.1f}" r="3" fill="{t["accent"]}"{anim("fade", 1.2)}/>')
        o.append(f'<rect x="{cx - bw / 2:.1f}" y="{bottom - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{color}"{anim("grow", 0.3 + i * 0.06)}/>')
        label = f"{d:%b}" if d.month != 1 or i == 0 else f"{d:%b} {d:%y}"
        o.append(text(cx, bottom + 20, label, t, size=11, color="text" if i == peak else "muted", weight=500 if i == peak else 400, anchor="middle"))

    # Figures: what the contributions were, as plain numbers.
    o.append(f'<line x1="{PAD}" y1="316" x2="{W - PAD}" y2="316" stroke="{t["hairline"]}"/>')
    col_w = (W - 2 * PAD) / len(figures)
    for i, (label, v) in enumerate(figures):
        x = PAD + col_w * i
        o.append(text(x, 346, label, t, size=12, color="muted", attrs=anim("fade", 1.0 + i * 0.1)))
        o.append(text(x, 376, f"{v:,}", t, size=24, color="text", family=SERIF, weight=500, attrs=anim("rise", 1.0 + i * 0.1)))

    o.append("</svg>")
    return "\n".join(o)


def clip(value, limit):
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def commits_card(commits, t, today):
    H = 72 + max(1, len(commits)) * 56 + 8
    o = frame(W, H, t, "My latest public commits on GitHub", ["serif", "sans", "sans500"])
    o.append(text(PAD, 44, f"Latest public commits · updated {today.day} {today:%b %Y}", t, size=12, color="muted", attrs=anim("fade")))
    if not commits:
        o.append(text(PAD, 92, "No public commits yet", t, size=14))
    # Timeline: a hairline spine, one dot per commit, the newest in the accent.
    dot_x = PAD + 6
    if len(commits) > 1:
        o.append(f'<line x1="{dot_x}" y1="86" x2="{dot_x}" y2="{86 + (len(commits) - 1) * 56}" stroke="{t["hairline"]}"/>')
    for i, c in enumerate(commits):
        y = 92 + i * 56
        when = datetime.datetime.fromisoformat(c["date"])
        delay = 0.1 + i * 0.1
        if i == 0:
            o.append(pulse(dot_x, y - 6, 4, t, 1.2))
        o.append(f'<circle cx="{dot_x}" cy="{y - 6}" r="4" fill="{t["accent"] if i == 0 else t["fill"]}"{anim("fade", delay)}/>')
        o.append(text(PAD + 28, y, clip(c["message"], 72), t, size=14, color="text", weight=500, attrs=anim("rise", delay)))
        o.append(text(W - PAD, y, f"{when.day} {when:%b %Y}, {when:%H:%M}", t, size=12, color="muted", anchor="end", attrs=anim("fade", delay)))
        o.append(text(PAD + 28, y + 22, f"{c['repo']} · {c['sha']}", t, size=12, color="muted", attrs=anim("fade", delay + 0.1)))
    o.append("</svg>")
    return "\n".join(o)


def languages_card(repos, t):
    sizes = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            sizes[edge["node"]["name"]] = sizes.get(edge["node"]["name"], 0) + edge["size"]
    total = sum(sizes.values())
    ranked = sorted(sizes.items(), key=lambda kv: -kv[1])
    rows = ranked[:5]
    rest = sum(v for _, v in ranked[5:])
    if rest:
        rows.append(("Other", rest))

    H = 72 + max(1, len(rows)) * 32 + 16
    o = frame(W, H, t, "Languages in my public repositories, by share of code", ["sans", "sans500"])
    o.append(text(PAD, 44, "Languages in public repositories, by share of code", t, size=12, color="muted"))
    if not total:
        o.append(text(PAD, 88, "No public code yet", t, size=14))
    track_x, track_w = PAD + 168, W - 2 * PAD - 168 - 72
    for i, (name, v) in enumerate(rows):
        y = 88 + i * 32
        share = v / total
        pct = "<1%" if share < 0.005 else f"{share * 100:.0f}%"
        fill = t["accent"] if i == 0 else t["fill"]
        o.append(text(PAD, y, name, t, size=14, color="text", weight=500, attrs=anim("rise", i * 0.12)))
        o.append(f'<rect x="{track_x}" y="{y - 7}" width="{track_w}" height="6" rx="3" fill="{t["grid"]}"/>')
        o.append(f'<rect x="{track_x}" y="{y - 7}" width="{max(3.0, track_w * share):.1f}" height="6" rx="3" fill="{fill}"{anim("growx", 0.2 + i * 0.12)}/>')
        o.append(text(W - PAD, y, pct, t, anchor="end", attrs=anim("fade", 0.6 + i * 0.12)))
    o.append("</svg>")
    return "\n".join(o)


# ---- Static assets -----------------------------------------------------------


def network(t):
    """A small neural network: signals travel input to output, nodes light as they pass."""
    layers = [3, 4, 4, 2]
    xs = [596, 676, 756, 836]
    cy, gap = 92, 30
    nodes = [[(x, cy + (j - (n - 1) / 2) * gap) for j in range(n)] for x, n in zip(xs, layers)]
    o = [
        f'<defs><radialGradient id="glow"><stop offset="0" stop-color="{t["accent"]}" stop-opacity=".22"/>'
        f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient></defs>',
        f'<circle cx="716" cy="{cy}" r="150" fill="url(#glow)" class="breathe"/>',
    ]
    for a, b in zip(nodes, nodes[1:]):
        for (x1, y1) in a:
            for (x2, y2) in b:
                o.append(f'<line x1="{x1}" y1="{y1:.0f}" x2="{x2}" y2="{y2:.0f}" stroke="{t["hairline"]}" pathLength="1"{anim("draw", 0.4 + x1 / 2000)}/>')
    # Each signal is a short dash running along one route through the layers.
    routes = [(0, 1, 2, 0), (2, 3, 1, 1), (1, 0, 3, 0), (0, 2, 0, 1), (2, 1, 2, 1)]
    for k, route in enumerate(routes):
        d = "M" + " L".join(f"{nodes[l][j][0]} {nodes[l][j][1]:.0f}" for l, j in enumerate(route))
        o.append(f'<path d="{d}" fill="none" stroke="{t["accent"]}" stroke-width="3" stroke-linecap="round" pathLength="1" opacity="0"{anim("signal", 1.2 + k * 0.64)}/>')
    for l, layer in enumerate(nodes):
        out = l == len(nodes) - 1
        for j, (x, y) in enumerate(layer):
            o.append(f'<circle cx="{x}" cy="{y:.0f}" r="{6 if out else 5}" fill="{t["canvas"]}" stroke="{t["accent"] if out else t["fill"]}" stroke-width="1.5"{anim("fade", 0.4 + l * 0.15)}/>')
            o.append(f'<circle cx="{x}" cy="{y:.0f}" r="{3 if out else 2.5}" fill="{t["accent"]}"{anim("blink", 1.2 + l * 0.35 + j * 0.5)}/>')
    return o


def hero(t):
    H = 240
    o = frame(W, H, t, f"{NAME}, {ROLE.lower()}. Now: {' and '.join(NOW)}. Focus: {', '.join(FOCUS)}", ["serif", "sans", "sans500"])
    o += network(t)
    o.append(text(PAD, 64, "Hello, I'm", t, size=13, color="muted", weight=500, attrs=anim("fade")))
    o.append(text(PAD, 116, NAME, t, size=52, color="text", family=SERIF, weight=500, attrs=anim("rise", 0.1)))
    # One step per character reads as typing; the font is proportional, so it is close, not exact.
    o.append(text(PAD, 150, ROLE, t, size=16, attrs=f' style="animation:type 1.4s steps({len(ROLE)}) .6s backwards"'))
    o.append(f'<line x1="{PAD}" y1="180" x2="{W - PAD}" y2="180" stroke="{t["hairline"]}" pathLength="1"{anim("draw", 0.3)}/>')
    o.append(pulse(PAD + 4, 206, 4, t, 2.2))
    o.append(f'<circle cx="{PAD + 4}" cy="206" r="4" fill="{t["accent"]}"{anim("fade", 1.8)}/>')
    o.append(
        f'<text x="{PAD + 20}" y="210" font-family="{SANS}" font-size="13" fill="{t["muted"]}"{anim("rise", 1.9)}>'
        f'<tspan font-weight="500">Now</tspan><tspan dx="12" fill="{t["text"]}">{html.escape(", ".join(NOW))}</tspan></text>'
    )
    # Focus words roll upward in turn; the first is repeated at the end so the loop is seamless.
    fx = 300
    o.append(f'<defs><clipPath id="roll"><rect x="{fx + 52}" y="195" width="200" height="21"/></clipPath></defs>')
    o.append(text(fx, 210, "Focus", t, size=13, color="muted", weight=500, attrs=anim("rise", 2.0)))
    words = "".join(text(fx + 56, 210 + i * 20, w, t, size=13, color="text") for i, w in enumerate(FOCUS + FOCUS[:1]))
    o.append(f'<g clip-path="url(#roll)"{anim("rise", 2.0)}><g class="cycle" style="animation-delay:3s">{words}</g></g>')
    o.append(text(W - PAD, 210, DEGREE, t, size=12, color="muted", anchor="end", attrs=anim("fade", 2.1)))
    o.append("</svg>")
    return "\n".join(o)


def work(t):
    H = 200
    o = frame(W, H, t, f"Now: {' and '.join(NOW)}. Completed: {' and '.join(COMPLETED)}", ["serif", "sans", "sans500"])
    o.append(f'<line x1="{W / 2}" y1="32" x2="{W / 2}" y2="{H - 32}" stroke="{t["hairline"]}" pathLength="1"{anim("draw", 0.2)}/>')
    o.append(f'<defs><linearGradient id="sheen"><stop offset="0" stop-color="{t["accent"]}" stop-opacity="0"/>'
             f'<stop offset=".5" stop-color="{t["accent"]}"/><stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></linearGradient></defs>')
    for c, (label, meta, items, live) in enumerate([("Now", "in progress", NOW, True), ("Completed", "shipped", COMPLETED, False)]):
        x0 = PAD + c * W / 2
        nx = x0 + 8
        ys = [100 + i * 52 for i in range(len(items))]
        o.append(text(x0, 48, label, t, size=12, color="muted", weight=500, attrs=anim("fade", c * 0.2)))
        # A git-graph spine joins the projects in each column.
        if len(ys) > 1:
            stroke = f'stroke="{t["accent"]}" stroke-opacity="0.5"' if live else f'stroke="{t["fill"]}" stroke-opacity="0.6"'
            o.append(f'<line x1="{nx}" y1="{ys[0] - 8}" x2="{nx}" y2="{ys[-1] - 8}" {stroke} stroke-width="2" pathLength="1"{anim("draw", 0.2 + c * 0.2)}/>')
        for i, (y, item) in enumerate(zip(ys, items)):
            d = 0.3 + c * 0.2 + i * 0.15
            tx, tw = x0 + 36, W / 2 - 2 * PAD - 36
            if live:
                o.append(pulse(nx, y - 8, 5, t, 1.5 + i * 0.6))
                o.append(f'<circle cx="{nx}" cy="{y - 8}" r="9" fill="{t["ring"]}"{anim("fade", d)}/>')
                o.append(f'<circle cx="{nx}" cy="{y - 8}" r="5" fill="{t["accent"]}"{anim("fade", d)}/>')
                # Work in progress: a track with a sheen sweeping along it.
                o.append(f'<defs><clipPath id="track{i}"><rect x="{tx}" y="{y + 18}" width="{tw}" height="3" rx="1.5"/></clipPath></defs>')
                o.append(f'<rect x="{tx}" y="{y + 18}" width="{tw}" height="3" rx="1.5" fill="{t["grid"]}"{anim("growx", d + 0.2)}/>')
                o.append(f'<g clip-path="url(#track{i})"><rect x="{tx}" y="{y + 18}" width="120" height="3" fill="url(#sheen)" class="shimmer" style="animation-delay:{d + 1:.2f}s"/></g>')
            else:
                o.append(f'<circle cx="{nx}" cy="{y - 8}" r="9" fill="{t["canvas"]}" stroke="{t["fill"]}" stroke-width="1.5"{anim("fade", d)}/>')
                o.append(f'<path d="M{nx - 4} {y - 8} l3 3 l5 -6" fill="none" stroke="{t["secondary"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" pathLength="1"{anim("draw", d + 0.4)}/>')
            o.append(text(tx, y, item, t, size=24, color="text" if live else "secondary", family=SERIF, weight=500, attrs=anim("rise", d)))
            o.append(text(x0 + W / 2 - 2 * PAD, y, meta, t, size=12, color="accent" if live else "muted", weight=500 if live else 400, anchor="end", attrs=anim("fade", d + 0.3)))
    o.append("</svg>")
    return "\n".join(o)


def contact_tile(label, icon, t, i=0):
    """One link: icon and label drawn together, so they align on every screen."""
    w, h = 132, 40
    with open(os.path.join(ROOT, "assets", "icons", icon + ".svg"), encoding="utf-8") as f:
        paths = "".join(f'<path d="{d}"/>' for d in re.findall(r'<path d="([^"]+)"', f.read()))
    o = frame(w, h, t, label, ["sans500"], border=False)
    o.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="8" fill="none" stroke="{t["hairline"]}"/>')
    o.append(f'<g{anim("rise", i * 0.1)}><g transform="translate(14 12)" fill="{t["muted"]}">{paths}</g>')
    o.append(text(40, 25, label, t, size=13, color="text", weight=500) + "</g>")
    o.append("</svg>")
    return "\n".join(o)


# ---- Sample data and entry point --------------------------------------------


def sample():
    """Plausible fake data for local previews. Never published."""
    import random

    rnd = random.Random(7)
    start = datetime.date.today() - datetime.timedelta(days=364)
    days = [
        {"date": (start + datetime.timedelta(days=i)).isoformat(), "contributionCount": rnd.choice([0, 0, 1, 2, 3, 5, 8]) * (1 + (i // 120))}
        for i in range(365)
    ]
    weeks = [{"contributionDays": days[i : i + 7]} for i in range(0, 365, 7)]
    langs = [("Python", 182000), ("JavaScript", 141000), ("HTML", 64000), ("CSS", 28000), ("Java", 22000), ("C", 6000), ("Shell", 900)]
    return {
        "contributionsCollection": {
            "totalCommitContributions": 612,
            "totalIssueContributions": 18,
            "totalPullRequestContributions": 47,
            "totalPullRequestReviewContributions": 9,
            "restrictedContributionsCount": 0,
            "contributionCalendar": {"totalContributions": sum(d["contributionCount"] for d in days), "weeks": weeks},
        },
        "repositories": {"nodes": [{"languages": {"edges": [{"size": s, "node": {"name": n}} for n, s in langs]}}]},
        "commits": [
            {"date": "2026-12-04T18:39:03+05:30", "repo": "shawdi1557/shawdi1557", "sha": "996334b", "message": "Redesign the hero and work card with motion graphics"},
            {"date": "2026-12-01T13:14:38+05:30", "repo": "shawdi1557/shawdi1557", "sha": "2f893eb", "message": "Redesign profile README"},
            {"date": "2026-10-23T14:30:21+05:30", "repo": "Mints-ai/SHIELD-DESK", "sha": "29ec3d2", "message": "Merge origin/main into Ak and resolve disconnect grace conflicts, a deliberately long message"},
        ],
    }


def write(path, svg):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg + "\n")


def main():
    if "--assets" in sys.argv:
        for name, t in THEMES.items():
            write(os.path.join(ROOT, "assets", f"hero-{name}.svg"), hero(t))
            write(os.path.join(ROOT, "assets", f"work-{name}.svg"), work(t))
            for i, (file, label, icon) in enumerate(CONTACT):
                write(os.path.join(ROOT, "assets", "contact", f"{file}-{name}.svg"), contact_tile(label, icon, t, i))
        print("assets written")
        return

    if "--sample" in sys.argv:
        user = sample()
    else:
        user = load(os.environ["LOGIN"], os.environ["GH_TOKEN"])
        user["commits"] = load_commits(os.environ["LOGIN"], os.environ["GH_TOKEN"])
    today = datetime.date.today()
    for name, t in THEMES.items():
        write(os.path.join(OUT, f"activity-{name}.svg"), activity_card(user["contributionsCollection"], t, today))
        write(os.path.join(OUT, f"commits-{name}.svg"), commits_card(user["commits"], t, today))
        write(os.path.join(OUT, f"languages-{name}.svg"), languages_card(user["repositories"]["nodes"], t))
    print("cards written:", user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "contributions")


if __name__ == "__main__":
    main()
