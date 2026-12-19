#!/usr/bin/env python3
"""Generate the profile README cards (light + dark SVGs).

Usage:
  python scripts/gen.py            # uses GITHUB_TOKEN for live stats if set,
                                   # otherwise draws the stats card with sample data
"""
import json
import os
import urllib.request
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
W = 840

SANS = ("Inter, Pretendard, -apple-system, 'Apple SD Gothic Neo', 'Segoe UI', "
        "'Noto Sans KR', 'Malgun Gothic', Helvetica, Arial, sans-serif")
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

THEMES = {
    "dark": dict(fg="#e6edf3", mut="#8b949e", faint="#3d444d", line="#262c33",
                 acc="#f5a524", acc2="#7d5a1e", panel="#161b22"),
    "light": dict(fg="#1f2328", mut="#59636e", faint="#c8d1da", line="#e3e8ee",
                  acc="#b45309", acc2="#f3d9b1", panel="#f6f8fa"),
}

MOTION = """@media (prefers-reduced-motion:no-preference){
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes fade{from{opacity:0;transform:translateY(4px)}}
@keyframes grow{from{transform:scaleY(0)}}
@keyframes growx{from{transform:scaleX(0)}}
@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}
.wm path{stroke-dasharray:1 1;animation:draw 1s cubic-bezier(.6,0,.2,1) both}
.in{animation:fade .6s ease-out both}
.bar{transform-box:fill-box;transform-origin:bottom;animation:grow .7s cubic-bezier(.2,0,0,1) both}
.bx{transform-box:fill-box;transform-origin:left;animation:growx .8s cubic-bezier(.2,0,0,1) .2s both}
.cur{animation:blink 1.1s steps(1) 1.4s infinite}
}"""


def svg(h, body, label, t):
    style = (f"text{{font-family:{SANS};fill:{t['fg']}}}.m{{font-family:{MONO}}}"
             f".mut{{fill:{t['mut']}}}.acc{{fill:{t['acc']}}}"
             + ("" if os.environ.get("STATIC") else MOTION))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" '
            f'viewBox="0 0 {W} {h}" role="img" aria-label="{escape(label)}">'
            f"<style>{style}</style>{body}</svg>")


def header(title, right, t, y=44):
    return (f'<text x="0" y="{y}" font-size="30" font-weight="600">{escape(title)}</text>'
            f'<text x="{W}" y="{y}" font-size="15" text-anchor="end" class="mut">{escape(right)}</text>'
            f'<rect x="0" y="{y + 18}" width="{W}" height="1" fill="{t["line"]}"/>')


# ---------- wordmark: a small stroke alphabet of my own ----------
# Each glyph: (advance width, [polylines]) in a 1-unit-tall box, y grows downward.
GLYPHS = {
    "K": (0.62, [[(0, 0), (0, 1)], [(0.6, 0), (0, 0.6)], [(0.2, 0.4), (0.62, 1)]]),
    "O": (0.74, "O"),
    "L": (0.52, [[(0, 0), (0, 1), (0.52, 1)]]),
    "I": (0.0, [[(0, 0), (0, 1)]]),
    "F": (0.5, [[(0.5, 0), (0, 0), (0, 1)], [(0, 0.48), (0.4, 0.48)]]),
    "A": (0.66, [[(0, 1), (0.33, 0), (0.66, 1)], [(0.16, 0.52), (0.5, 0.52)]]),
    "W": (0.9, [[(0, 0), (0.2, 1), (0.45, 0.3), (0.7, 1), (0.9, 0)]]),
}


def wordmark(text, x0, y0, size, gap):
    paths, x = [], x0
    for ch in text:
        adv, lines = GLYPHS[ch]
        if lines == "O":
            rx, ry = adv * size / 2, size / 2
            cx, cy = x + rx, y0 + ry
            d = (f"M{cx:.1f},{y0:.1f}A{rx:.1f},{ry:.1f} 0 1 1 {cx:.1f},{y0 + size:.1f}"
                 f"A{rx:.1f},{ry:.1f} 0 1 1 {cx:.1f},{y0:.1f}")
            paths.append(d)
        else:
            for pl in lines:
                pts = " ".join(f"{x + px * size:.1f},{y0 + py * size:.1f}" for px, py in pl)
                paths.append("M" + pts.replace(" ", "L"))
        x += adv * size + gap
    out = "".join(f'<path d="{d}" pathLength="1" style="animation-delay:{i * 0.06:.2f}s"/>'
                  for i, d in enumerate(paths))
    return out, x - gap


def hero(p, t):
    size, gap = 96, 30
    g, end = wordmark(p["wordmark"], 4, 30, size, gap)
    scale = min(1.0, (W - 40) / end)
    body = (f'<g class="wm" transform="scale({scale:.4f})" fill="none" stroke="{t["fg"]}" '
            f'stroke-width="{11 / scale:.1f}" stroke-linecap="square" stroke-linejoin="miter" stroke-miterlimit="2">{g}</g>')
    cx = end * scale + 14
    body += f'<rect class="cur" x="{min(cx, W - 14):.1f}" y="{30 + size * scale - 14:.1f}" width="14" height="14" fill="{t["acc"]}"/>'
    y = 30 + size * scale + 62
    body += f'<text class="in" style="animation-delay:.9s" x="0" y="{y:.0f}" font-size="24">{escape(p["tagline"])}</text>'
    if p.get("subtitle"):
        y += 34
        body += f'<text class="in mut" style="animation-delay:1s" x="0" y="{y:.0f}" font-size="17">{escape(p["subtitle"])}</text>'
    y += 44
    cwd, cmd = p["prompt"]
    body += (f'<g class="in" style="animation-delay:1.2s"><rect x="0" y="{y - 24:.0f}" width="{W}" height="40" rx="6" fill="{t["panel"]}"/>'
             f'<text class="m" x="16" y="{y + 1:.0f}" font-size="15"><tspan class="acc">{escape(cwd)}</tspan>'
             f'<tspan class="mut"> ❯ </tspan>{escape(cmd)}</text></g>')
    h = int(y + 40)
    return svg(h, body, f"{p['wordmark']} — {p['tagline']}", t)


# ---------- GitHub stats ----------
GQL = """query($login:String!){user(login:$login){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date}}}
  totalCommitContributions totalPullRequestContributions totalIssueContributions}
 followers{totalCount}
 repositories(ownerAffiliations:OWNER,isFork:false,first:100,privacy:PUBLIC){totalCount nodes{stargazerCount
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}}}"""


def fetch_stats(login):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return None
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": GQL, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    u = json.load(urllib.request.urlopen(req))["data"]["user"]
    cc = u["contributionsCollection"]
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"])
             for w in cc["contributionCalendar"]["weeks"]]
    langs = {}
    for r in u["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    return dict(total=cc["contributionCalendar"]["totalContributions"], weeks=weeks[-52:],
                commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                issues=cc["totalIssueContributions"],
                stars=sum(r["stargazerCount"] for r in u["repositories"]["nodes"]),
                repos=u["repositories"]["totalCount"], followers=u["followers"]["totalCount"],
                langs=langs, sample=False)


def sample_stats():
    import math
    weeks = [max(0, int(6 + 5 * math.sin(i / 4) + (i % 7) * 1.3 + (14 if i in (38, 44, 47) else 0)))
             for i in range(52)]
    return dict(total=sum(weeks), weeks=weeks, commits=412, prs=18, issues=9, stars=12,
                repos=14, followers=8, sample=True,
                langs={"Java": 52, "JavaScript": 21, "Python": 14, "Shell": 8, "HTML": 5})


def stats_card(login, s, t):
    body = header("GitHub", f"@{login}" + ("  ·  preview data" if s["sample"] else ""), t)
    y = 104
    body += (f'<text x="0" y="{y}" font-size="17">Contributions in the last year</text>'
             f'<text class="m" x="{W}" y="{y}" font-size="20" text-anchor="end">{s["total"]:,}</text>')
    top, ch = y + 22, 96
    mx = max(s["weeks"]) or 1
    bw = W / len(s["weeks"])
    for i, v in enumerate(s["weeks"]):
        h = max(2, v / mx * ch)
        col = t["acc"] if v == mx else t["mut"]
        body += (f'<rect class="bar" style="animation-delay:{i * 0.012:.3f}s" x="{i * bw + 1:.1f}" '
                 f'y="{top + ch - h:.1f}" width="{bw - 3:.1f}" height="{h:.1f}" fill="{col}" opacity="{1 if v == mx else .55}"/>')
    base = top + ch
    body += f'<rect x="0" y="{base + 1}" width="{W}" height="1" fill="{t["line"]}"/>'
    today = date.today()
    prev = None
    for i in range(len(s["weeks"])):
        d = today - timedelta(weeks=len(s["weeks"]) - 1 - i)
        if prev is not None and d.month != prev and i < len(s["weeks"]) - 2:
            body += f'<text class="m mut" x="{i * bw:.1f}" y="{base + 22}" font-size="12">{d.strftime("%b")}</text>'
        prev = d.month
    # languages
    y = base + 66
    body += f'<text x="0" y="{y}" font-size="17">Top languages</text>'
    tot = sum(s["langs"].values()) or 1
    langs = sorted(s["langs"].items(), key=lambda kv: -kv[1])[:5]
    x, by = 0.0, y + 18
    shades = [t["acc"], t["fg"], t["mut"], t["faint"], t["faint"]]
    body += '<g class="bx">'
    for i, (n, v) in enumerate(langs):
        w = v / tot * W
        body += f'<rect x="{x:.1f}" y="{by}" width="{max(w - 3, 2):.1f}" height="8" fill="{shades[i]}"/>'
        x += w
    body += "</g>"
    ly = by + 40
    for i, (n, v) in enumerate(langs):
        cx = (i % 3) * 280
        ry = ly + (i // 3) * 28
        body += (f'<rect x="{cx}" y="{ry - 10}" width="10" height="10" fill="{shades[i]}"/>'
                 f'<text x="{cx + 18}" y="{ry}" font-size="15">{escape(n)}</text>'
                 f'<text class="m mut" x="{cx + 250}" y="{ry}" font-size="14" text-anchor="end">{v / tot * 100:.1f}%</text>')
    # numbers
    y = ly + 40 + 30
    body += f'<rect x="0" y="{y - 26}" width="{W}" height="1" fill="{t["line"]}"/>'
    cells = [("Commits", s["commits"]), ("Pull requests", s["prs"]), ("Issues", s["issues"]),
             ("Stars", s["stars"]), ("Repositories", s["repos"]), ("Followers", s["followers"])]
    cw = W / len(cells)
    for i, (k, v) in enumerate(cells):
        cx = i * cw
        body += (f'<g class="in" style="animation-delay:{0.6 + i * 0.08:.2f}s">'
                 f'<text class="m" x="{cx}" y="{y + 12}" font-size="28">{v:,}</text>'
                 f'<text class="mut" x="{cx}" y="{y + 38}" font-size="13">{k}</text></g>')
    h = y + 56
    return svg(h, body, f"GitHub stats for @{login}: {s['total']} contributions in the last year", t)


def text_width(s, size):
    return sum(size * (1.0 if ord(c) > 0x2e80 else 0.56) for c in s)


def wrap(s, size, width):
    lines, cur = [], ""
    for word in s.split(" "):
        cand = (cur + " " + word).strip()
        if cur and text_width(cand, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    return lines + [cur]


def table_card(title, right, rows, t, keyw=200, mono_key=False):
    body = header(title, right, t)
    y = 100
    for i, (k, v) in enumerate(rows):
        lines = wrap(v, 17, W - keyw)
        tsp = "".join(f'<tspan x="{keyw}" dy="{0 if j == 0 else 26}">{escape(l)}</tspan>'
                      for j, l in enumerate(lines))
        kc = "m mut" if mono_key else "mut"
        body += (f'<g class="in" style="animation-delay:{i * 0.07:.2f}s">'
                 f'<text class="{kc}" x="0" y="{y}" font-size="15">{escape(k)}</text>'
                 f'<text x="{keyw}" y="{y}" font-size="17">{tsp}</text></g>')
        y += 26 * (len(lines) - 1)
        if i < len(rows) - 1:
            body += f'<rect x="0" y="{y + 18}" width="{W}" height="1" fill="{t["line"]}"/>'
        y += 50
    label = title + " — " + " / ".join(f"{k}: {v}" for k, v in rows)
    return svg(y - 10, body, label, t)


def about_card(items, t):
    body = header("About", "", t)
    y = 100
    for i, line in enumerate(items):
        body += (f'<g class="in" style="animation-delay:{i * 0.07:.2f}s">'
                 f'<rect x="0" y="{y - 11}" width="8" height="8" fill="{t["acc"]}"/>'
                 f'<text x="24" y="{y}" font-size="17">{escape(line)}</text></g>')
        y += 38
    return svg(y - 14, body, "About — " + " / ".join(items), t)


def timeline_card(rows, t):
    body = header("Timeline", f"{len(rows)} projects", t)
    y, rail = 104, 186
    first = y
    for i, (period, proj, org, tech) in enumerate(rows):
        dot = t["acc"] if i == 0 else t["mut"]
        body += (f'<g class="in" style="animation-delay:{i * 0.05:.2f}s">'
                 f'<text class="m mut" x="0" y="{y}" font-size="13">{escape(period)}</text>'
                 f'<rect x="{rail - 4}" y="{y - 10}" width="8" height="8" fill="{dot}"/>'
                 f'<text x="{rail + 22}" y="{y}" font-size="17">{escape(proj)}</text>'
                 f'<text class="mut" x="{rail + 22}" y="{y + 22}" font-size="14">{escape(org)}'
                 f'<tspan class="m" font-size="12" dx="10">{escape(tech)}</tspan></text></g>')
        y += 58
    body = (f'<rect x="{rail - 0.5}" y="{first - 6}" width="1" height="{y - first - 46}" fill="{t["line"]}"/>'
            + body)
    label = "Timeline — " + " / ".join(f"{a} {b} ({c})" for a, b, c, _ in rows)
    return svg(y - 22, body, label, t)


def footer(p, t):
    body = (f'<rect x="0" y="0" width="{W}" height="1" fill="{t["line"]}"/>'
            f'<text class="m mut" x="0" y="34" font-size="14">github.com/{escape(p["login"])}</text>'
            f'<text class="m" x="{W}" y="34" font-size="14" text-anchor="end">'
            f'<tspan class="mut">tokens generated locally </tspan><tspan class="acc">■</tspan></text>')
    return svg(50, body, f"{p['login']} — github.com/{p['login']}", t)


def main():
    p = json.loads((ROOT / "profile.json").read_text())
    stats = fetch_stats(p["login"]) or sample_stats()
    ASSETS.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        cards = {
            "hero": hero(p, t),
            "github": stats_card(p["login"], stats, t),
            "about": about_card(p["about"], t),
            "lab": table_card(p["lab"]["title"], p["lab"]["note"], p["lab"]["rows"], t),
            "skills": table_card("Tech Stack", "", p["skills"], t),
            "timeline": timeline_card(p["timeline"], t),
            "highlights": table_card("Highlights", "", p["highlights"], t, keyw=150, mono_key=True),
            "footer": footer(p, t),
        }
        for k, v in cards.items():
            (ASSETS / f"{k}-{name}.svg").write_text(v)
    print("stats:", "sample" if stats["sample"] else "live")


if __name__ == "__main__":
    main()
