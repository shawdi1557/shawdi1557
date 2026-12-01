"""Build the profile README's activity and language cards from live GitHub data.

Writes a dark and a light version of each card to ./output. The README picks
one with <picture> and prefers-color-scheme, so both GitHub themes get a card
drawn for them.

Run locally against sample data:  python profile_cards.py --sample
"""

import datetime
import html
import json
import os
import sys
import urllib.request

OUT = "output"
W = 880
PAD = 32
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"

# One neutral ramp per GitHub theme. The accent is GitHub's own contribution
# green and marks one thing per card: the busiest month, the lead language.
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


def text(x, y, value, t, *, size=13, color="secondary", family=SANS, weight=400, anchor="start", extra=""):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
        f'fill="{t[color]}" text-anchor="{anchor}" style="font-variant-numeric:tabular-nums"{extra}>'
        f"{html.escape(str(value))}</text>"
    )


def frame(h, t, title):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" aria-labelledby="t">',
        f'<title id="t">{html.escape(title)}</title>',
        f'<rect x="0.5" y="0.5" width="{W - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["hairline"]}"/>',
    ]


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
    o = frame(H, t, f"{cal['totalContributions']:,} contributions in the last 12 months, by month")

    # Header: the total on the left, the busiest month on the right.
    o.append(text(PAD, 44, f"Last 12 months · updated {today.day} {today:%b %Y}", t, color="muted"))
    o.append(
        f'<text x="{PAD}" y="80" font-family="{SANS}" fill="{t["text"]}" style="font-variant-numeric:tabular-nums">'
        f'<tspan font-size="32" font-weight="500">{cal["totalContributions"]:,}</tspan>'
        f'<tspan font-size="16" fill="{t["secondary"]}" dx="8">contributions</tspan></text>'
    )
    if peak >= 0:
        o.append(text(W - PAD, 44, "Busiest month", t, color="muted", anchor="end"))
        o.append(text(W - PAD, 76, f"{dates[peak]:%B %Y} · {vals[peak]:,}", t, size=16, color="text", anchor="end"))

    # Chart: muted grid, neutral bars, the busiest month in the accent.
    left, right, top, bottom = PAD + 40, W - PAD, 120, 280
    top_val, step = nice_top(max(vals) if vals else 0)
    for i in range(5):
        y = bottom - (bottom - top) * i / 4
        o.append(f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" stroke="{t["grid"]}"/>')
        o.append(text(left - 12, y + 4, f"{int(step * i):,}", t, size=12,color="muted", family=MONO, anchor="end"))

    slot = (right - left) / max(1, len(vals))
    bw = slot * 0.6
    for i, (v, d) in enumerate(zip(vals, dates)):
        cx = left + slot * i + slot / 2
        h = max(2.0, (bottom - top) * v / top_val) if top_val else 2.0
        color = t["accent"] if i == peak else t["bar"]
        o.append(f'<rect x="{cx - bw / 2:.1f}" y="{bottom - h:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{color}"/>')
        label = f"{d:%b}" if d.month != 1 or i == 0 else f"{d:%b} {d:%y}"
        o.append(text(cx, bottom + 20, label, t, size=12,color="text" if i == peak else "muted", family=MONO, anchor="middle"))

    # Figures: what the contributions were, as plain numbers.
    o.append(f'<line x1="{PAD}" y1="316" x2="{W - PAD}" y2="316" stroke="{t["hairline"]}"/>')
    col_w = (W - 2 * PAD) / len(figures)
    for i, (label, v) in enumerate(figures):
        x = PAD + col_w * i
        o.append(text(x, 348, label, t, color="muted"))
        o.append(text(x, 376, f"{v:,}", t, size=20, color="text", family=MONO))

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
    o = frame(H, t, "Languages in my public repositories, by share of code")
    o.append(text(PAD, 44, "Languages in public repositories, by share of code", t, color="muted"))
    if not total:
        o.append(text(PAD, 88, "No public code yet", t, size=14))
    track_x, track_w = PAD + 168, W - 2 * PAD - 168 - 72
    for i, (name, v) in enumerate(rows):
        y = 88 + i * 32
        share = v / total
        pct = "<1%" if share < 0.005 else f"{share * 100:.0f}%"
        fill = t["accent"] if i == 0 else t["fill"]
        o.append(text(PAD, y, name, t, size=14, color="text"))
        o.append(f'<rect x="{track_x}" y="{y - 7}" width="{track_w}" height="6" rx="3" fill="{t["grid"]}"/>')
        o.append(f'<rect x="{track_x}" y="{y - 7}" width="{max(3.0, track_w * share):.1f}" height="6" rx="3" fill="{fill}"/>')
        o.append(text(W - PAD, y, pct, t, family=MONO, anchor="end"))
    o.append("</svg>")
    return "\n".join(o)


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


def main():
    user = sample() if "--sample" in sys.argv else load(os.environ["LOGIN"], os.environ["GH_TOKEN"])
    today = datetime.date.today()
    os.makedirs(OUT, exist_ok=True)
    for name, t in THEMES.items():
        with open(os.path.join(OUT, f"activity-{name}.svg"), "w", encoding="utf-8") as f:
            f.write(activity_card(user["contributionsCollection"], t, today))
        with open(os.path.join(OUT, f"languages-{name}.svg"), "w", encoding="utf-8") as f:
            f.write(languages_card(user["repositories"]["nodes"], t))
    print("cards written:", user["contributionsCollection"]["contributionCalendar"]["totalContributions"], "contributions")


if __name__ == "__main__":
    main()
