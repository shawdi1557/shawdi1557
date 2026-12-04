"""Draw every image on the profile README, in a dark and a light version.

    python profile_cards.py            activity and language cards from live GitHub data, into ./output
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
NOW = ["ITHUB Website", "Classio"]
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


def hero(t):
    H = 200
    o = frame(W, H, t, f"{NAME}, {ROLE.lower()}. Now: {' and '.join(NOW)}", ["serif", "sans", "sans500"])
    o.append(text(PAD, 80, NAME, t, size=48, color="text", family=SERIF, weight=500, attrs=anim("rise")))
    # One step per character reads as typing; the font is proportional, so it is close, not exact.
    o.append(text(PAD, 112, ROLE, t, size=16, attrs=f' style="animation:type 1.4s steps({len(ROLE)}) .5s backwards"'))
    o.append(text(W - PAD, 112, DEGREE, t, size=12, color="muted", anchor="end", attrs=anim("fade", 1.6)))
    o.append(f'<line x1="{PAD}" y1="136" x2="{W - PAD}" y2="136" stroke="{t["hairline"]}" pathLength="1"{anim("draw", 0.3)}/>')
    o.append(pulse(PAD + 4, 164, 4, t, 2.2))
    o.append(f'<circle cx="{PAD + 4}" cy="164" r="4" fill="{t["accent"]}"{anim("fade", 1.8)}/>')
    o.append(
        f'<text x="{PAD + 20}" y="168" font-family="{SANS}" font-size="13" fill="{t["muted"]}"{anim("rise", 1.9)}>'
        f'<tspan font-weight="500">Now</tspan><tspan dx="12" fill="{t["secondary"]}">{html.escape(", ".join(NOW))}</tspan></text>'
    )
    o.append("</svg>")
    return "\n".join(o)


def work(t):
    H = 200
    o = frame(W, H, t, f"Now: {' and '.join(NOW)}. Completed: {' and '.join(COMPLETED)}", ["serif", "sans", "sans500"])
    o.append(f'<line x1="{W / 2}" y1="32" x2="{W / 2}" y2="{H - 32}" stroke="{t["hairline"]}"/>')
    for c, (label, meta, items, live) in enumerate([("Now", "in progress", NOW, True), ("Completed", "shipped", COMPLETED, False)]):
        x0 = PAD + c * W / 2
        nx = x0 + 6
        ys = [100 + i * 52 for i in range(len(items))]
        o.append(text(x0, 48, label, t, size=12, color="muted", weight=500, attrs=anim("fade", c * 0.2)))
        # A git-graph spine joins the projects in each column.
        if len(ys) > 1:
            stroke = f'stroke="{t["accent"]}" stroke-opacity="0.5"' if live else f'stroke="{t["fill"]}" stroke-opacity="0.6"'
            o.append(f'<line x1="{nx}" y1="{ys[0] - 8}" x2="{nx}" y2="{ys[-1] - 8}" {stroke} stroke-width="2" pathLength="1"{anim("draw", 0.2 + c * 0.2)}/>')
        for i, (y, item) in enumerate(zip(ys, items)):
            d = 0.3 + c * 0.2 + i * 0.15
            if live:
                o.append(pulse(nx, y - 8, 5, t, 1.5 + i * 0.6))
                o.append(f'<circle cx="{nx}" cy="{y - 8}" r="9" fill="{t["ring"]}"{anim("fade", d)}/>')
                o.append(f'<circle cx="{nx}" cy="{y - 8}" r="5" fill="{t["accent"]}"{anim("fade", d)}/>')
            else:
                o.append(f'<circle cx="{nx}" cy="{y - 8}" r="5" fill="{t["canvas"]}" stroke="{t["fill"]}" stroke-width="2"{anim("fade", d)}/>')
            o.append(text(x0 + 32, y, item, t, size=24, color="text" if live else "secondary", family=SERIF, weight=500, attrs=anim("rise", d)))
            o.append(text(x0 + W / 2 - 2 * PAD, y, meta, t, size=12, color="muted", anchor="end", attrs=anim("fade", d + 0.3)))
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

    user = sample() if "--sample" in sys.argv else load(os.environ["LOGIN"], os.environ["GH_TOKEN"])
    today = datetime.date.today()
    for name, t in THEMES.items():
        write(os.path.join(OUT, f"activity-{name}.svg"), activity_card(user["contributionsCollection"], t, today))
        write(os.path.join(OUT, f"languages-{name}.svg"), languages_card(user["repositories"]["nodes"], t))
    print("cards written:", user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "contributions")


if __name__ == "__main__":
    main()
