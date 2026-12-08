"""Builds the GitHub stats and top-languages cards for the profile README.

Runs in GitHub Actions, so the cards are self-hosted and do not depend on any
third-party stats service. With only the workflow's GITHUB_TOKEN the cards
count public activity; add a STATS_TOKEN secret (a personal access token with
read:user) to count private contributions as well.

Usage: python scripts/stats.py <username> <output-dir>
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    pullRequests { totalCount }
    issues { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, first: 100, privacy: PUBLIC) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount date } }
      }
    }
  }
}
"""


def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    return body["data"]["user"]


def streaks(days: list) -> tuple:
    """Current and longest daily streaks from the contribution calendar."""
    today = dt.date.today().isoformat()
    counts = [d["contributionCount"] for d in days if d["date"] <= today]
    longest = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0
        longest = max(longest, run)
    current = 0
    # A streak is still alive if today has no contributions yet.
    tail = counts[:-1] if counts and counts[-1] == 0 else counts
    for c in reversed(tail):
        if c == 0:
            break
        current += 1
    return current, longest


# Notebook output inflates byte counts, so it is left out of the language card.
IGNORED_LANGUAGES = {"Jupyter Notebook"}


def summarize(user: dict) -> dict:
    repos = user["repositories"]["nodes"]
    langs: dict = {}
    for repo in repos:
        for edge in repo["languages"]["edges"]:
            name = edge["node"]["name"]
            if name in IGNORED_LANGUAGES:
                continue
            entry = langs.setdefault(name, {"size": 0, "color": edge["node"]["color"] or "#8b949e"})
            entry["size"] += edge["size"]
    cc = user["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    current, longest = streaks(days)
    return {
        "stars": sum(r["stargazerCount"] for r in repos),
        "repos": user["repositories"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "prs": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "commits": cc["totalCommitContributions"],
        "contributions": cc["contributionCalendar"]["totalContributions"]
        + cc.get("restrictedContributionsCount", 0),
        "current_streak": current,
        "longest_streak": longest,
        "languages": sorted(langs.items(), key=lambda kv: -kv[1]["size"])[:8],
    }


FONT = "'Segoe UI', Ubuntu, 'Helvetica Neue', Arial, sans-serif"
CARD_STYLE = f"""
    .t {{ font-family: {FONT}; }}
    .h {{ font-size: 18px; font-weight: 700; fill: #e6edf3; }}
    .l {{ font-size: 14px; fill: #8b949e; }}
    .v {{ font-size: 15px; font-weight: 700; fill: #e6edf3; }}
    .row {{ opacity: 0; animation: in .6s ease-out forwards; }}
    @keyframes in {{ from {{ opacity: 0; transform: translateX(-8px); }} to {{ opacity: 1; transform: none; }} }}
"""
BG = """<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#0d1117"/><stop offset="100%" stop-color="#161b2e"/>
  </linearGradient></defs>"""


def fmt(n: int) -> str:
    return f"{n / 1000:.1f}k" if n >= 10000 else f"{n:,}"


def stats_card(s: dict) -> str:
    w, h = 495, 210
    rows = [
        ("★", "#e3b341", "Total stars", s["stars"]),
        ("⎇", "#7ee787", "Commits (past year)", s["commits"]),
        ("⇄", "#79c0ff", "Pull requests", s["prs"]),
        ("◉", "#ff7b72", "Issues", s["issues"]),
        ("▣", "#d2a8ff", "Public repos", s["repos"]),
    ]
    body = []
    for i, (icon, color, label, value) in enumerate(rows):
        y = 78 + i * 25
        body.append(
            f'<g class="row" style="animation-delay:{0.15 * i + 0.2:.2f}s">'
            f'<text class="t" x="25" y="{y}" fill="{color}" font-size="15">{icon}</text>'
            f'<text class="t l" x="48" y="{y}">{label}</text>'
            f'<text class="t v" x="285" y="{y}" text-anchor="end">{fmt(value)}</text></g>'
        )
    # contribution ring
    r, cx, cy = 60, 395, 108
    circ = 2 * 3.14159 * r
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <style>{CARD_STYLE}
    .ring {{ stroke-dasharray: {circ:.1f}; stroke-dashoffset: {circ:.1f}; animation: draw 1.6s ease-out .3s forwards; }}
    @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
  </style>
  {BG}
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="url(#bg)" stroke="#30363d"/>
  <text class="t h" x="25" y="38">Aravind's GitHub stats</text>
  {''.join(body)}
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#21262d" stroke-width="9"/>
  <circle class="ring" cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#a78bfa" stroke-width="9"
          stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>
  <text class="t" x="{cx}" y="{cy + 3}" text-anchor="middle" font-size="24" font-weight="800" fill="#e6edf3">{fmt(s['contributions'])}</text>
  <text class="t l" x="{cx}" y="{cy + 22}" text-anchor="middle" font-size="11">contributions</text>
  <text class="t l" x="{cx}" y="{cy + 88}" text-anchor="middle" font-size="12">🔥 {s['current_streak']}d streak · best {s['longest_streak']}d</text>
</svg>
"""


def languages_card(s: dict) -> str:
    w, h = 495, 210
    langs = s["languages"]
    total = sum(v["size"] for _, v in langs) or 1
    bar_x, bar_w, x = 25, w - 50, 25.0
    bar = []
    for name, v in langs:
        seg = bar_w * v["size"] / total
        bar.append(f'<rect x="{x:.2f}" y="56" width="{seg:.2f}" height="10" fill="{v["color"]}"/>')
        x += seg
    legend = []
    for i, (name, v) in enumerate(langs):
        col, row = i % 2, i // 2
        lx, ly = 25 + col * 230, 100 + row * 26
        legend.append(
            f'<g class="row" style="animation-delay:{0.1 * i + 0.2:.2f}s">'
            f'<circle cx="{lx + 6}" cy="{ly - 5}" r="6" fill="{v["color"]}"/>'
            f'<text class="t l" x="{lx + 20}" y="{ly}"><tspan fill="#e6edf3">{escape(name)}</tspan> '
            f'{100 * v["size"] / total:.1f}%</text></g>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <style>{CARD_STYLE}
    .bar {{ transform-origin: {bar_x}px 0; transform: scaleX(0); animation: grow 1.2s ease-out .2s forwards; }}
    @keyframes grow {{ to {{ transform: scaleX(1); }} }}
  </style>
  {BG}
  <clipPath id="bc"><rect x="{bar_x}" y="56" width="{bar_w}" height="10" rx="5"/></clipPath>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="url(#bg)" stroke="#30363d"/>
  <text class="t h" x="25" y="38">Most used languages</text>
  <g clip-path="url(#bc)"><g class="bar">{''.join(bar)}</g></g>
  {''.join(legend)}
</svg>
"""


def main() -> None:
    login, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if os.environ.get("STATS_FIXTURE"):
        user = json.load(open(os.environ["STATS_FIXTURE"]))
    else:
        user = fetch(login, os.environ["GITHUB_TOKEN"])
    s = summarize(user)
    with open(os.path.join(out, "stats.svg"), "w") as f:
        f.write(stats_card(s))
    with open(os.path.join(out, "languages.svg"), "w") as f:
        f.write(languages_card(s))
    print(json.dumps({k: v for k, v in s.items() if k != "languages"}))


if __name__ == "__main__":
    main()
