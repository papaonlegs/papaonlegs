"""Draws the profile images from live GitHub data into out/, and writes README.md.
Runs daily in .github/workflows/profile.yml; by hand: python3 profile/build.py (needs the gh CLI)."""
import base64, datetime as dt, html, json, math, pathlib, re, subprocess, textwrap, urllib.request

USER = "papaonlegs"
PROJECTS = ["rattle-registry", "moult", "rattle-toml", "rattle-encoder", "rattle-sqlite", "wont-scale"]
ROLES = ["scaling systems and teams", "core maintainer, Open Rattle", "organiser, AI Builders London"]
STACK = [("BACKEND", ["Rattle", "Python", "Java", "SQL"]),
         ("OPS / INFRA", ["Google Cloud", "Bazel", "GitHub Actions"]),
         ("FRONTEND", ["TypeScript", "React", "HTML"])]
SHORT = {"Rattle": "Rs", "Python": "Py", "Java": "Jv", "Google Cloud": "GC", "Bazel": "Bz", "GitHub Actions": "GA",
         "TypeScript": "TS", "React": "Re", "SQL": "SQ", "HTML": "<>"}
ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = f"https://raw.githubusercontent.com/{USER}/{USER}/profile-assets/"
SANS = '-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif'
MONO = '"SF Mono",Menlo,Consolas,monospace'
THEMES = {"light": dict(bg="#fafafa", fg="#1a1a1a", muted="#666", rule="#ddd"),
          "dark": dict(bg="#121212", fg="#eaeaea", muted="#999", rule="#2e2e2e")}
OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
for old in OUT.glob("*.svg"): old.unlink()
W = 830

# ---- live data
def gql(q):
    return json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + q]))["data"]
today = dt.date.today()
me = gql('{user(login:"%s"){createdAt avatarUrl(size:240) followers{totalCount} repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{name description stargazerCount forkCount primaryLanguage{name}}}}}' % USER)["user"]
joined = dt.date.fromisoformat(me["createdAt"][:10])
repos = {r["name"]: r for r in me["repositories"]["nodes"]}
days, per_year = {}, {}
for y in range(joined.year, today.year + 1):
    cal = gql('{user(login:"%s"){contributionsCollection(from:"%d-01-01T00:00:00Z",to:"%d-12-31T23:59:59Z"){contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}' % (USER, y, y))["user"]["contributionsCollection"]["contributionCalendar"]
    per_year[y] = cal["totalContributions"]
    for week in cal["weeks"]:
        for d in week["contributionDays"]:
            days[dt.date.fromisoformat(d["date"])] = d["contributionCount"]
longest = run = 0
for d in sorted(k for k in days if k <= today):
    run = run + 1 if days[d] else 0
    longest = max(longest, run)
current, d = 0, today if days.get(today) else today - dt.timedelta(1)
while days.get(d):
    current += 1; d -= dt.timedelta(1)
stars = sum(r["stargazerCount"] for r in repos.values())
followers = me["followers"]["totalCount"]
year_day = today.timetuple().tm_yday
year_len = dt.date(today.year, 12, 31).timetuple().tm_yday
year_pct = 100 * year_day / year_len
anniversary = joined.replace(year=today.year)
if anniversary < today: anniversary = joined.replace(year=today.year + 1)

# ---- drawing
def T(x, y, s, size, colour, weight=400, extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{colour}" {extra}>{html.escape(str(s))}</text>'
def M(x, y, s, size, colour, weight=400, extra=""):
    return T(x, y, s, size, colour, weight, f"font-family='{MONO}' " + extra)
def panel(c, w, h):
    return f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{c["bg"]}" stroke="{c["rule"]}"/>'
def label(c, x, y, s):
    return T(x, y, s, 12, c["muted"], 600, 'letter-spacing="1.2"')
def save(name, w, h, draw):
    for theme, c in THEMES.items():
        (OUT / f"{name}-{theme}.svg").write_text(
            f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}' font-family='{SANS}'>{draw(c)}</svg>")
def pic(name, alt, attrs='width="100%"', href=None):
    p = (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{RAW}{name}-dark.svg">'
         f'<img alt="{html.escape(alt)}" src="{RAW}{name}-light.svg" {attrs}></picture>')
    return f'<a href="{href}">{p}</a>' if href else p

# hero: name, typed role lines, GitHub picture inside turning rings
with urllib.request.urlopen(me["avatarUrl"]) as resp:
    avatar = f"data:{resp.headers.get_content_type()};base64," + base64.b64encode(resp.read()).decode()
def spin(cx, cy, dur, back=False):
    a, b = (360, 0) if back else (0, 360)
    return f'<animateTransform attributeName="transform" type="rotate" from="{a} {cx} {cy}" to="{b} {cx} {cy}" dur="{dur}s" repeatCount="indefinite"/>'
def hero(c):
    s = panel(c, W, 260) + T(48, 108, "Farouk Umar", 46, c["fg"], 600, 'letter-spacing="-0.5"')
    s += M(48, 164, ">", 20, c["muted"], 600)
    slot, total = 4, 4 * len(ROLES)
    for i, role in enumerate(ROLES):
        width = len(role) * 12.1 + 4
        a, b, end = i * slot / total, (i * slot + 1.4) / total, (i + 1) * slot / total
        if i == 0: times, vals = [0, b, end, 1], [0, width, 0, 0]
        elif i < len(ROLES) - 1: times, vals = [0, a, b, end, 1], [0, 0, width, 0, 0]
        else: times, vals = [0, a, b, 1], [0, 0, width, width]
        keys = ";".join(f"{t:.4f}" for t in times)
        widths = ";".join(f"{v:.0f}" for v in vals)
        s += (f'<clipPath id="t{i}"><rect x="74" y="140" height="34" width="{width if i == 0 else 0}">'
              f'<animate attributeName="width" dur="{total}s" repeatCount="indefinite" keyTimes="{keys}" values="{widths}" calcMode="linear"/></rect></clipPath>'
              f'<g clip-path="url(#t{i})">' + M(74, 164, role, 20, c["fg"]) + '</g>')
    s += T(48, 214, "London, UK", 13, c["muted"])
    cx, cy, fg, rule = 690, 130, c["fg"], c["rule"]
    # two ripples that grow out of the picture and fade
    for delay in ("0s", "1.8s"):
        s += (f'<circle cx="{cx}" cy="{cy}" r="68" fill="none" stroke="{fg}" opacity="0">'
              f'<animate attributeName="r" values="68;114" begin="{delay}" dur="3.6s" repeatCount="indefinite"/>'
              f'<animate attributeName="opacity" values="0.45;0" begin="{delay}" dur="3.6s" repeatCount="indefinite"/></circle>')
    s += f'<g><circle cx="{cx}" cy="{cy}" r="78" fill="none" stroke="{c["muted"]}" stroke-dasharray="3 9"/>{spin(cx, cy, 30)}</g>'
    s += f'<g><circle cx="{cx}" cy="{cy}" r="98" fill="none" stroke="{rule}"/><circle cx="{cx+98}" cy="{cy}" r="4.5" fill="{fg}"/>{spin(cx, cy, 12, True)}</g>'
    s += f'<g><circle cx="{cx}" cy="{cy}" r="67" fill="none" stroke="{fg}" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="105 316"/>{spin(cx, cy, 5)}</g>'
    s += (f'<clipPath id="face"><circle cx="{cx}" cy="{cy}" r="60"/></clipPath>'
          f'<image href="{avatar}" x="{cx-60}" y="{cy-60}" width="120" height="120" clip-path="url(#face)" preserveAspectRatio="xMidYMid slice"/>')
    return s
save("hero", W, 260, hero)

# socials
for key, title, sub in (("website", "Website", "papa.onle.gs"), ("linkedin", "LinkedIn", "umar-farouk-umar"), ("writing", "Writing", "papa.onle.gs/writing")):
    save("social-" + key, 210, 52, lambda c, title=title, sub=sub: panel(c, 204, 52) + T(16, 22, title, 14, c["fg"], 600)
         + M(16, 40, sub, 11, c["muted"]) + T(186, 31, "↗", 15, c["muted"], 400, 'text-anchor="end"'))

def divider(c):
    s = f'<rect x="0" y="15" width="{W//2-36}" height="1" fill="{c["rule"]}"/><rect x="{W//2+36}" y="15" width="{W//2-36}" height="1" fill="{c["rule"]}"/>'
    for i, x in enumerate((-16, 0, 16)):
        s += f'<circle cx="{W//2+x}" cy="15.5" r="3" fill="{c["fg"] if i == 1 else c["rule"]}"/>'
    return s
save("divider", W, 32, divider)

# project cards
def clip(text, width=52, lines=3):
    out = textwrap.wrap(text or "", width)
    if len(out) > lines:
        out = out[:lines]; out[-1] = out[-1][:width - 1].rstrip(" ,;:.") + "…"
    return out
for n, name in enumerate(PROJECTS, 1):
    r = repos[name]
    def card(c, n=n, name=name, r=r):
        s = panel(c, 409, 156) + T(385, 46, f"{n:02}", 34, c["rule"], 700, f"text-anchor='end' font-family='{MONO}'")
        s += T(22, 38, name, 17, c["fg"], 600)
        for i, line in enumerate(clip(r["description"])):
            s += T(22, 66 + i * 19, line, 13.5, c["muted"])
        lang = (r["primaryLanguage"] or {}).get("name", "")
        if name.startswith("rattle-") or name == "moult": lang = "Rattle"   # GitHub labels .rattle files as other languages
        s += f'<circle cx="27" cy="131" r="4.5" fill="{c["fg"]}"/>' + M(39, 135, lang, 12, c["fg"])
        s += M(387, 135, f"★ {r['stargazerCount']}   ⑂ {r['forkCount']}", 12, c["muted"], 400, 'text-anchor="end" xml:space="preserve"')
        return s
    save(f"project-{n}", 409, 156, card)

# terminal
def terminal(c):
    s = panel(c, W, 366) + f'<rect x="0" y="40" width="{W}" height="1" fill="{c["rule"]}"/>'
    for i in range(3): s += f'<circle cx="{22+i*22}" cy="20" r="5.5" fill="none" stroke="{c["muted"]}"/>'
    s += M(W/2, 25, f"{USER}@london: ~ — zsh", 12.5, c["muted"], 400, 'text-anchor="middle"')
    fg, mu = c["fg"], c["muted"]
    def line(y, parts):
        spans = "".join(f'<tspan fill="{col}" font-weight="{wt}">{html.escape(t)}</tspan>' for t, col, wt in parts)
        return f'<text x="22" y="{y}" font-size="13.5" font-family=\'{MONO}\' xml:space="preserve">{spans}</text>'
    cmd = lambda y, t: line(y, [("> ~ ", mu, 700), (t, fg, 400)])
    s += cmd(70, "whoami") + line(91, [(USER, fg, 700)])
    s += cmd(119, "cat profile.json")
    kv = lambda k, v: [(f'"{k}": ', mu, 400), (v, fg, 700), (", ", mu, 400)]
    s += line(140, [("{ ", mu, 400)] + kv("login", f'"{USER}"') + kv("based", '"London"'))
    s += line(161, [("  ", mu, 400)] + kv("repos", str(me["repositories"]["totalCount"])) + kv("followers", str(followers)) + kv("streak", str(current)) + [('"coffee": ', mu, 400), ("Infinity", fg, 700), (" }", mu, 400)])
    s += cmd(189, "uptime") + line(210, [("on GitHub ", mu, 400), (f"{(today-joined).days:,}", fg, 700), (f" days  ·  next anniversary in {(anniversary-today).days} days  ·  {today.year} is {year_pct:.1f}% done", mu, 400)])
    s += cmd(238, "ls ~/stack") + line(259, [("  ".join(x.lower().replace(" ", "-") for _, g in STACK for x in g), fg, 400)])
    s += line(291, [("> ~ ", mu, 700)]) + f'<rect x="55" y="279" width="8" height="15" fill="{fg}"><animate attributeName="opacity" values="1;0" calcMode="discrete" dur="1.1s" repeatCount="indefinite"/></rect>'
    s += f'<rect x="0" y="326" width="{W}" height="1" fill="{c["rule"]}"/>' + M(22, 351, f"[{USER}] 0:zsh*", 12, fg, 700)
    s += M(W-22, 351, f"git:main · {followers} followers · {today:%d-%b-%y}", 12, mu, 400, 'text-anchor="end"')
    return s
save("terminal", W, 366, terminal)

# stats
def stats(c):
    s = panel(c, W, 244) + label(c, 24, 34, "STATS · FROM GITHUB")
    tiles = [(f"CONTRIBUTIONS {today.year}", f"{per_year[today.year]:,}"), ("ALL-TIME", f"{sum(per_year.values()):,}"), ("CURRENT STREAK", f"{current} d"),
             ("LONGEST STREAK", f"{longest} d"), ("STARS EARNED", str(stars)), ("FOLLOWERS", str(followers))]
    for i, (k, v) in enumerate(tiles):
        x, y = 24 + (i % 3) * 194, 54 + (i // 3) * 88
        s += f'<rect x="{x}" y="{y}" width="182" height="78" rx="6" fill="none" stroke="{c["rule"]}"/>'
        s += T(x + 14, y + 26, k, 10.5, c["muted"], 600, 'letter-spacing="0.8"') + T(x + 14, y + 60, v, 26, c["fg"], 600)
    cx, cy, r = 718, 136, 68
    circ = 2 * math.pi * r
    s += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["rule"]}" stroke-width="7"/>'
    s += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["fg"]}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{circ*year_pct/100:.1f} {circ:.1f}" transform="rotate(-90 {cx} {cy})"/>'
    s += T(cx, cy - 16, today.year, 11, c["muted"], 600, 'text-anchor="middle"') + T(cx, cy + 10, f"{year_pct:.1f}%", 24, c["fg"], 600, 'text-anchor="middle"')
    s += T(cx, cy + 30, f"DAY {year_day}/{year_len}", 10, c["muted"], 600, 'text-anchor="middle"')
    return s
save("stats", W, 244, stats)

# tech stack orbit
def stack(c):
    s = panel(c, W, 370) + label(c, 24, 34, "TECH STACK · ORBIT")
    for i, (group, tools) in enumerate(STACK):
        y = 90 + i * 92
        s += M(24, y, f"0{i+1} — {group}", 11.5, c["muted"], 700) + T(24, y + 25, " · ".join(tools), 17, c["fg"], 600)
        s += f'<rect x="24" y="{y+38}" width="{40+i*30}" height="2" fill="{c["fg"]}"/>' + M(24, y + 57, f"ring {i+1} · {len(tools)} tools · orbit {34+i*20}s", 11, c["muted"])
    cx, cy = 620, 188
    for i, (_, tools) in enumerate(STACK):
        r, dur = 62 + i * 44, 34 + i * 20
        s += f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c["rule"]}" stroke-dasharray="3 6"/>'
        for j, tool in enumerate(tools):
            a0 = j * 360 / len(tools) + i * 40
            s += (f'<g><animateTransform attributeName="transform" type="rotate" from="{a0} {cx} {cy}" to="{a0+360} {cx} {cy}" dur="{dur}s" repeatCount="indefinite"/>'
                  f'<g transform="translate({cx+r} {cy})"><g><animateTransform attributeName="transform" type="rotate" from="{-a0}" to="{-a0-360}" dur="{dur}s" repeatCount="indefinite"/>'
                  f'<circle r="18" fill="{c["bg"]}" stroke="{c["rule"]}"/>' + M(0, 4.5, SHORT[tool], 12, c["fg"], 700, 'text-anchor="middle"') + '</g></g></g>')
    s += f'<circle cx="{cx}" cy="{cy}" r="28" fill="{c["fg"]}"/>' + T(cx, cy + 6, "FU", 17, c["bg"], 700, 'text-anchor="middle"')
    return s
save("stack", W, 370, stack)

# footer
def footer(c):
    s = panel(c, W, 110)
    x = 24
    for ch in f"{today:%Y%m%d}" * 3:
        w = 1 + int(ch) % 3
        s += f'<rect x="{x}" y="26" width="{w}" height="38" fill="{c["fg"]}"/>'; x += w + 3
    s += M(24, 84, f"{today:%Y %m %d}", 11, c["muted"], 400, 'letter-spacing="2"')
    s += M(W-24, 46, f"last build {today:%Y-%m-%d} · graphql data", 11.5, c["muted"], 400, 'text-anchor="end"')
    s += M(W-24, 68, "papa.onle.gs", 11.5, c["fg"], 700, 'text-anchor="end"')
    return s
save("footer", W, 110, footer)

# ---- README
cards = [pic(f"project-{n}", p, 'width="49%"', f"https://github.com/{USER}/{p}") for n, p in enumerate(PROJECTS, 1)]
blocks = [pic("hero", "Farouk Umar"),
    "\n".join([pic("social-website", "Website", 'height="52"', "https://papa.onle.gs"),
               pic("social-linkedin", "LinkedIn", 'height="52"', "https://linkedin.com/in/umar-farouk-umar-b8672522"),
               pic("social-writing", "Writing", 'height="52"', "https://papa.onle.gs/writing/")]),
    pic("divider", ""), "\n".join(cards[:2]), "\n".join(cards[2:4]), "\n".join(cards[4:]), pic("divider", ""),
    pic("terminal", "Terminal session: who I am, profile, uptime and stack"),
    pic("stats", "GitHub stats"),
    pic("stack", "Tech stack: " + ", ".join(x for _, g in STACK for x in g)),
    pic("footer", "papa.onle.gs", href="https://papa.onle.gs")]
md = "\n\n".join(f'<p align="center">\n{b}\n</p>' for b in blocks)
(ROOT / "README.md").write_text("<!-- Written by profile/build.py. The images are redrawn daily on the profile-assets branch. -->\n" + md + "\n")
for theme, bg, border in (("dark", "#0d1117", "#30363d"), ("light", "#ffffff", "#d0d7de")):
    b = re.sub(r'<source[^>]*>', '', md).replace(RAW, "").replace("-light.svg", f"-{theme}.svg")
    (OUT / f"preview-{theme}.html").write_text(
        f'<!doctype html><meta charset="utf-8"><body style="margin:0;background:{bg}"><div style="max-width:880px;margin:24px auto;border:1px solid {border};border-radius:6px;padding:24px;box-sizing:border-box">{b}</div>')
print(dict(year=per_year[today.year], all=sum(per_year.values()), current=current, longest=longest, stars=stars, followers=followers))
