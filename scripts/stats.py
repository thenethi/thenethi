"""Builds the GitHub stats, languages and contribution-graph cards for the
profile README, adding up several GitHub accounts that belong to one person.

Runs in GitHub Actions, so the cards are self-hosted and do not depend on any
third-party stats service. Only data GitHub shows publicly is read: public
repos, and private contribution *counts* for accounts that turned on
"Private contributions" on their profile. No repo names or code from private
work appear on the cards.

Usage: python scripts/stats.py <login[,login...]> <output-dir>
       (the first login is the main profile)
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
    user = (body.get("data") or {}).get("user")
    if user is None:
        print(f"warning: skipping {login}: {body.get('errors')}", file=sys.stderr)
    return user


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


def summarize(users: list) -> dict:
    langs: dict = {}
    per_day: dict = {}
    totals = dict(stars=0, repos=0, followers=0, prs=0, issues=0, commits=0,
                  private=0, contributions=0)
    for user in users:
        repos = user["repositories"]["nodes"]
        for repo in repos:
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                if name in IGNORED_LANGUAGES:
                    continue
                entry = langs.setdefault(name, {"size": 0, "color": edge["node"]["color"] or "#8b949e"})
                entry["size"] += edge["size"]
        cc = user["contributionsCollection"]
        for w in cc["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                per_day[d["date"]] = per_day.get(d["date"], 0) + d["contributionCount"]
        totals["stars"] += sum(r["stargazerCount"] for r in repos)
        totals["repos"] += user["repositories"]["totalCount"]
        totals["followers"] += user["followers"]["totalCount"]
        totals["prs"] += user["pullRequests"]["totalCount"]
        totals["issues"] += user["issues"]["totalCount"]
        totals["commits"] += cc["totalCommitContributions"]
        totals["private"] += cc.get("restrictedContributionsCount", 0)
        # The calendar total already includes shared private contribution counts.
        totals["contributions"] += cc["contributionCalendar"]["totalContributions"]
    days = [{"date": k, "contributionCount": v} for k, v in sorted(per_day.items())]
    current, longest = streaks(days)
    return {
        **totals,
        "accounts": len(users),
        "days": days,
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
        ("⎇", "#7ee787", "Public commits (past year)", s["commits"]),
        ("🔒", "#8b949e", "Private contributions", s["private"]),
        ("⇄", "#79c0ff", "Pull requests", s["prs"]),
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
  <text class="t l" x="{cx}" y="{cy + 22}" text-anchor="middle" font-size="11">this year</text>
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


def graph_card(s: dict) -> str:
    """Contribution heatmap for all accounts combined, cells fading in by week."""
    days = s["days"][-371:]
    if not days:
        return ""
    first = dt.date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    cell, gap, left, top = 12, 3, 40, 60
    nweeks = (offset + len(days) + 6) // 7
    w, h = left + nweeks * (cell + gap) + 20, top + 7 * (cell + gap) + 40
    nonzero = sorted(d["contributionCount"] for d in days if d["contributionCount"])
    levels = [nonzero[int(len(nonzero) * q)] for q in (0.25, 0.5, 0.75)] if nonzero else [1, 2, 3]
    palette = ["#161b22", "#2e1065", "#5b21b6", "#8b5cf6", "#c4b5fd"]

    def color(c: int) -> str:
        if c == 0:
            return palette[0]
        return palette[1 + sum(c > lv for lv in levels)]

    cells, months, last_month = [], [], None
    for i, d in enumerate(days):
        idx = i + offset
        wk, dow = idx // 7, idx % 7
        x, y = left + wk * (cell + gap), top + dow * (cell + gap)
        date = dt.date.fromisoformat(d["date"])
        if dow == 0 and date.month != last_month and wk < nweeks - 1:
            months.append(f'<text class="t l" x="{x}" y="{top - 8}" font-size="11">{date:%b}</text>')
            last_month = date.month
        cells.append(
            f'<rect class="c" style="animation-delay:{wk * 0.025:.3f}s" x="{x}" y="{y}" width="{cell}" '
            f'height="{cell}" rx="2.5" fill="{color(d["contributionCount"])}">'
            f'<title>{d["contributionCount"]} on {d["date"]}</title></rect>'
        )
    legend_x = w - 20 - 5 * (cell + gap) - 70
    legend = "".join(
        f'<rect x="{legend_x + 35 + i * (cell + gap)}" y="{h - 26}" width="{cell}" height="{cell}" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(palette)
    )
    dlabels = "".join(
        f'<text class="t l" x="{left - 8}" y="{top + r * (cell + gap) + 10}" text-anchor="end" font-size="10">{n}</text>'
        for r, n in ((1, "Mon"), (3, "Wed"), (5, "Fri"))
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <style>{CARD_STYLE}
    .c {{ opacity: 0; animation: pop .4s ease-out forwards; }}
    @keyframes pop {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}
  </style>
  {BG}
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="url(#bg)" stroke="#30363d"/>
  <text class="t h" x="{left}" y="30">{s['contributions']:,} contributions in the last year</text>
  <text class="t l" x="{w - 20}" y="30" text-anchor="end" font-size="12">across {s['accounts']} GitHub accounts</text>
  {''.join(months)}{dlabels}
  {''.join(cells)}
  <text class="t l" x="{legend_x}" y="{h - 16}" font-size="11">Less</text>{legend}
  <text class="t l" x="{legend_x + 40 + 5 * (cell + gap)}" y="{h - 16}" font-size="11">More</text>
</svg>
"""


def main() -> None:
    logins, out = sys.argv[1].split(","), sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if os.environ.get("STATS_FIXTURE"):
        fixture = json.load(open(os.environ["STATS_FIXTURE"]))
        users = [fixture for _ in logins]
    else:
        users = [u for u in (fetch(l.strip(), os.environ["GITHUB_TOKEN"]) for l in logins) if u]
    if not users:
        raise SystemExit("no accounts could be read")
    s = summarize(users)
    with open(os.path.join(out, "graph.svg"), "w") as f:
        f.write(graph_card(s))
    with open(os.path.join(out, "stats.svg"), "w") as f:
        f.write(stats_card(s))
    with open(os.path.join(out, "languages.svg"), "w") as f:
        f.write(languages_card(s))
    print(json.dumps({k: v for k, v in s.items() if k not in ("languages", "days")}))


if __name__ == "__main__":
    main()
