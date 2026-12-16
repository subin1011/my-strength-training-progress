"""Shareable visual report (HTML). Pure rendering: takes the game state, returns an HTML string."""
import base64, html, math
from datetime import date, datetime

e = html.escape
ICON = {"Push": "💥", "Pull": "🧗", "Legs": "🦵", "Power": "⚡", "Core": "🛡️", "Conditioning": "🔥"}
RANK_ICON = ["🪖", "🎖️", "🥉", "🥈", "🥇", "🏅", "⭐", "🌟", "🗡️", "🦅", "🦸"]


def journey_svg(lvl, xp, xp_for_level, ranks, maxl=50):
    W, H, L, R, T, B = 760, 330, 46, 20, 24, 40
    top = xp_for_level(maxl)
    X = lambda n: L + (n - 1) / (maxl - 1) * (W - L - R)
    Y = lambda v: H - B - v / top * (H - T - B)
    cols = ["#1b2438", "#16202f"]
    bands = ""
    for i, (lv, name) in enumerate(ranks):
        end = ranks[i + 1][0] if i + 1 < len(ranks) else maxl + 1
        x0, x1 = X(lv), X(min(end, maxl))
        bands += f'<rect x="{x0:.0f}" y="{T}" width="{max(x1-x0,6):.0f}" height="{H-T-B}" fill="{cols[i%2]}"/>'
        bands += f'<text x="{(x0+x1)/2:.0f}" y="{H-B+14}" text-anchor="middle" class="tk">{lv}</text>'
    pts = [(n, xp_for_level(n)) for n in range(1, maxl + 1)]
    path = " ".join(f"{X(n):.1f},{Y(v):.1f}" for n, v in pts)
    done = " ".join(f"{X(n):.1f},{Y(v):.1f}" for n, v in pts if n <= lvl)
    ux = X(lvl + (xp - xp_for_level(lvl)) / max(xp_for_level(min(lvl + 1, maxl)) - xp_for_level(lvl), 1)) if lvl < maxl else X(maxl)
    uy = Y(xp)
    lab_x = min(max(ux, 90), W - 100)
    return f'''<svg viewBox="0 0 {W} {H}" class="journey" role="img" aria-label="Level {lvl} of {maxl}">
<defs><linearGradient id="gj" x1="0" x2="1"><stop offset="0" stop-color="#3ddc97"/><stop offset=".6" stop-color="#ffb020"/><stop offset="1" stop-color="#ff5a3c"/></linearGradient>
<filter id="gl"><feGaussianBlur stdDeviation="5"/></filter></defs>{bands}
<polyline points="{path}" fill="none" stroke="#39445a" stroke-width="3" stroke-dasharray="2 6" stroke-linecap="round"/>
<polyline points="{done}" fill="none" stroke="url(#gj)" stroke-width="5" stroke-linecap="round"/>
<circle cx="{ux:.1f}" cy="{uy:.1f}" r="16" fill="#ffb020" filter="url(#gl)" opacity=".8"/>
<circle cx="{ux:.1f}" cy="{uy:.1f}" r="8" fill="#fff" stroke="#ffb020" stroke-width="4"/>
<line x1="{ux:.1f}" y1="{uy-12:.1f}" x2="{lab_x:.1f}" y2="{max(uy-46,T+14):.1f}" stroke="#ffb020" stroke-width="2"/>
<rect x="{lab_x-62:.0f}" y="{max(uy-74,T-6):.0f}" width="124" height="30" rx="15" fill="#ffb020"/>
<text x="{lab_x:.0f}" y="{max(uy-54,T+14):.0f}" text-anchor="middle" class="you">YOU · LEVEL {lvl}</text>
<text x="{L}" y="{T-8}" class="tk">XP</text><text x="{W-R}" y="{H-B+30}" text-anchor="end" class="tk">Level →</text>
<text x="{W-R-4}" y="{T+14}" text-anchor="end" class="goal">🦸 Super Soldier</text></svg>'''


def radar_svg(vals, size=300):
    n = len(vals)
    c, r = size / 2, size / 2 - 52
    pt = lambda i, k: (c + r * k * math.sin(2 * math.pi * i / n), c - r * k * math.cos(2 * math.pi * i / n))
    g = ""
    for k in (.25, .5, .75, 1):
        g += f'<polygon points="{" ".join("%.1f,%.1f" % pt(i, k) for i in range(n))}" fill="none" stroke="#2b3547"/>'
    for i in range(n):
        g += f'<line x1="{c}" y1="{c}" x2="{pt(i,1)[0]:.1f}" y2="{pt(i,1)[1]:.1f}" stroke="#2b3547"/>'
    poly = " ".join("%.1f,%.1f" % pt(i, max(v, .04)) for i, (_, v) in enumerate(vals))
    lab = ""
    for i, (name, v) in enumerate(vals):
        x, y = pt(i, 1.28)
        lab += f'<text x="{x:.0f}" y="{y:.0f}" text-anchor="middle" class="rl">{ICON.get(name,"💪")}<tspan x="{x:.0f}" dy="14">{e(name)} {v*100:.0f}%</tspan></text>'
    return f'<svg viewBox="0 0 {size} {size}" class="radar"><defs><linearGradient id="gr" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#3ddc97" stop-opacity=".7"/><stop offset="1" stop-color="#5aa9ff" stop-opacity=".7"/></linearGradient></defs>{g}<polygon points="{poly}" fill="url(#gr)" stroke="#5aa9ff" stroke-width="2.5"/>{lab}</svg>'


def ring(pct, label, sub, color):
    r, c = 34, 2 * math.pi * 34
    return (f'<div class="ringbox"><svg viewBox="0 0 90 90"><circle cx="45" cy="45" r="{r}" fill="none" stroke="#222b3a" stroke-width="10"/>'
            f'<circle cx="45" cy="45" r="{r}" fill="none" stroke="{color}" stroke-width="10" stroke-linecap="round" stroke-dasharray="{c*pct/100:.1f} {c:.1f}" transform="rotate(-90 45 45)"/>'
            f'<text x="45" y="50" text-anchor="middle" class="rt">{label}</text></svg><small>{e(sub)}</small></div>')


def calendar(sessions, today, weeks=12):
    from datetime import timedelta
    start = today - timedelta(days=weeks * 7 - 1 + today.weekday() - 6 if False else weeks * 7 - 1)
    start -= timedelta(days=start.weekday())
    cells = ""
    d = start
    while d <= today:
        k = d.isoformat()
        s = sessions.get(k)
        col = {"push": "#ff7a3c", "pull": "#5aa9ff", "leg": "#3ddc97"}.get(s, "#1c2433") if s is not None else "#1c2433"
        cells += f'<i style="background:{col};grid-row:{d.weekday()+1}" title="{k} {s or ""}"></i>'
        d += timedelta(days=1)
    return f'<div class="cal">{cells}</div><p class="mut sm"><b style="color:#ff7a3c">■</b> Push &nbsp;<b style="color:#5aa9ff">■</b> Pull &nbsp;<b style="color:#3ddc97">■</b> Leg</p>'


def spark(points, color, unit, w=300, h=90):
    pts = [(datetime.strptime(d, "%Y-%m-%d").toordinal(), v) for d, v in points if v is not None]
    if not pts:
        return '<div class="empty">No data yet</div>'
    if len(pts) == 1:
        return f'<div class="big" style="color:{color}">{pts[0][1]:g}<small> {unit}</small></div><div class="mut sm">First reading. Trend appears after your next log.</div>'
    x0, x1 = pts[0][0], pts[-1][0]
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    pad = (hi - lo) * .3 or 1
    X = lambda x: 6 + (x - x0) / ((x1 - x0) or 1) * (w - 12)
    Y = lambda v: h - 8 - (v - lo + pad) / (hi - lo + 2 * pad) * (h - 16)
    p = " ".join(f"{X(x):.1f},{Y(v):.1f}" for x, v in pts)
    area = f"{X(x0):.1f},{h} {p} {X(x1):.1f},{h}"
    ch = pts[-1][1] - pts[0][1]
    return (f'<div class="big" style="color:{color}">{pts[-1][1]:g}<small> {unit}</small> <span class="chg">{ch:+.1f}</span></div>'
            f'<svg viewBox="0 0 {w} {h}"><polygon points="{area}" fill="{color}" opacity=".15"/><polyline points="{p}" fill="none" stroke="{color}" stroke-width="3" stroke-linejoin="round"/>'
            f'<circle cx="{X(x1):.1f}" cy="{Y(pts[-1][1]):.1f}" r="5" fill="{color}"/></svg>')


def avatar_block(store_dir):
    for name in ("avatar.png", "avatar.jpg", "avatar.webp"):
        f = store_dir / "physique" / name
        if f.exists():
            ext = f.suffix[1:]
            return f'<img class="avatar" src="data:image/{ext};base64,{base64.b64encode(f.read_bytes()).decode()}" alt="Anime avatar">'
    return '<div class="avatar ph"><svg viewBox="0 0 120 160"><circle cx="60" cy="34" r="22" fill="#2b3547"/><path d="M14 150c2-48 18-68 46-68s44 20 46 68z" fill="#2b3547"/></svg><small>Your anime hero appears here</small></div>'


def render(S):
    st, L, lvl, xp = S["st"], S["st"]["L"], S["st"]["level"], S["st"]["total"]
    cur, nxt = S["xp_for"](lvl), S["xp_for"](min(lvl + 1, 50))
    pct = 100 if lvl >= 50 else (xp - cur) / (nxt - cur) * 100
    ranks = L["ranks"]
    rank = S["rank"]
    groups = {}
    for l in L["ladders"]:
        g = groups.setdefault(l["group"], [0, 0])
        g[0] += st["cleared"][l["id"]]
        g[1] += len(l["rungs"])
    vals = [(k, a / b) for k, (a, b) in groups.items()]
    done, total = sum(a for a, _ in groups.values()), sum(b for _, b in groups.values())
    body = st["body"]
    wt = [(b["date"], S["f"](b["weight_kg"])) for b in body if S["f"](b["weight_kg"])]
    bf = [(b["date"], S["f"](b["bf_pct"])) for b in body if S["f"](b["bf_pct"])]
    bm = [(b["date"], S["f"](b["bmi"])) for b in body if S["f"](b["bmi"])]
    # rank badge row
    rb = ""
    for i, (lv, name) in enumerate(ranks):
        on = lvl >= lv
        rb += f'<div class="rk {"on" if on else ""} {"cur" if name == rank else ""}"><span>{RANK_ICON[i]}</span><b>{e(name)}</b><small>Lv {lv}</small></div>'
    # exercise tiles sorted by group
    tiles = ""
    for l in L["ladders"]:
        c, n = st["cleared"][l["id"]], len(l["rungs"])
        p = c / n * 100
        ng = l["rungs"][c] if c < n else None
        nxt_t = f"Next: {e(ng[0])} {ng[1]}×{ng[2]}{'s' if l['unit']=='s' else ''}" if ng else "MAXED ✔"
        tiles += (f'<div class="tile"><div class="ico">{ICON.get(l["group"],"💪")}</div><div class="tb"><b>{e(l["name"])}</b><div class="bar"><i style="width:{p:.0f}%"></i></div>'
                  f'<small>Level {c+1} of {n+1} · {nxt_t}</small></div></div>')
    w = S["workout"]
    wk = ""
    for it in w["items"]:
        g = it.get("goal")
        wk += f'<li><b>{e(it["name"].split(" ",1)[1] if it["name"][:1].isalpha() and it["name"][1:2].isdigit() else it["name"])}</b><span>{e(it["sets"])}</span>' + (f'<em>🎯 {e(g)}</em>' if g else "") + "</li>"
    bonus = f'<div class="bonus">⭐ Bonus quest: {e(w["bonus"]["name"])} → {e(w["bonus"]["goal"])}</div>' if w["bonus"] else ""
    recent = "".join(f'<li><b>+{x:.0f}</b> {e(why)}</li>' for d, x, why in st["events"][-6:][::-1] if x)
    prof = S["profile"]
    ringhtml = (ring(pct, f"{pct:.0f}%", f"to Level {min(lvl+1,50)}", "#ffb020") + ring(done / total * 100, f"{done}", f"of {total} steps done", "#3ddc97")
                + ring(min(S["streak"] * 20, 100), f"{S['streak']}", "workout streak", "#ff7a3c")
                + ring(max(0, min(100, (25 - bf[-1][1]) / 13 * 100)) if bf else 0, f"{bf[-1][1]:g}%" if bf else "–", "body fat (goal 12%)", "#c792ea"))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Strength Quest</title><style>
:root{{--bg:#0b0f17;--card:#141b27;--ink:#eef2f8;--mut:#8f9db3;--acc:#ffb020;--line:#212b3b}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(1200px 600px at 20% -10%,#1d2a44 0,transparent 60%),radial-gradient(900px 500px at 100% 0,#3a1f10 0,transparent 55%),var(--bg);color:var(--ink);font:16px/1.5 system-ui,Segoe UI,Roboto,sans-serif}}
main{{max-width:1000px;margin:auto;padding:22px}}h2{{font-size:1.15rem;margin:34px 0 12px;letter-spacing:.02em}}h2 small{{color:var(--mut);font-weight:400}}
.hero{{position:relative;overflow:hidden;border-radius:26px;padding:28px;background:linear-gradient(135deg,#1a2640 0,#241a12 100%);border:1px solid #2f3b52;display:grid;grid-template-columns:230px 1fr;gap:28px;align-items:center}}
.hero:before{{content:"";position:absolute;inset:0;background:repeating-linear-gradient(115deg,transparent 0 22px,rgba(255,255,255,.025) 22px 23px)}}
.avatar{{width:230px;height:290px;object-fit:cover;border-radius:20px;border:3px solid var(--acc);box-shadow:0 0 40px rgba(255,176,32,.35);position:relative}}
.avatar.ph{{display:grid;place-items:center;background:#0f1520;text-align:center;color:var(--mut)}}.avatar.ph svg{{width:110px}}
.hero>div{{position:relative}}.tag{{display:inline-block;background:var(--acc);color:#1a1200;font-weight:800;font-size:.75rem;padding:3px 12px;border-radius:99px;letter-spacing:.1em}}
.lvl{{font-size:5.4rem;font-weight:900;line-height:1;background:linear-gradient(180deg,#fff,#ffb020 70%,#ff6a1a);-webkit-background-clip:text;color:transparent}}.lvl small{{font-size:1.4rem;color:var(--mut);-webkit-text-fill-color:var(--mut)}}
.rankname{{font-size:1.9rem;font-weight:800}}.xpbar{{height:20px;background:#0a0e15;border-radius:99px;overflow:hidden;margin:12px 0 6px;border:1px solid #2a3547}}.xpbar i{{display:block;height:100%;background:linear-gradient(90deg,#3ddc97,#ffb020,#ff5a3c);border-radius:99px}}
.mut{{color:var(--mut)}}.sm{{font-size:.85rem}}.card{{background:var(--card);border:1px solid var(--line);border-radius:20px;padding:18px}}
.rings{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}.ringbox{{text-align:center}}.ringbox svg{{width:100%;max-width:120px}}.rt{{fill:#fff;font-size:17px;font-weight:800}}.ringbox small{{display:block;color:var(--mut);font-size:.8rem}}
svg{{max-width:100%}}.journey{{width:100%}}.tk{{fill:#8f9db3;font-size:11px}}.you{{fill:#1a1200;font-size:13px;font-weight:800}}.goal{{fill:#ff8a5c;font-size:13px;font-weight:700}}.rl{{fill:#cdd6e4;font-size:12px}}.radar{{width:100%;max-width:340px;margin:auto;display:block}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}.ranks{{display:grid;grid-template-columns:repeat(auto-fit,minmax(86px,1fr));gap:8px}}
.rk{{text-align:center;padding:10px 4px;border-radius:14px;background:#10161f;border:1px solid var(--line);opacity:.45;filter:grayscale(.8)}}.rk.on{{opacity:1;filter:none;border-color:#3a4a66}}.rk.cur{{border-color:var(--acc);box-shadow:0 0 18px rgba(255,176,32,.4)}}
.rk span{{font-size:1.7rem;display:block}}.rk b{{font-size:.78rem;display:block}}.rk small{{color:var(--mut)}}
.tiles{{display:grid;grid-template-columns:repeat(auto-fill,minmax(290px,1fr));gap:10px}}.tile{{display:flex;gap:12px;align-items:center;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:12px}}
.ico{{font-size:1.8rem;width:46px;height:46px;display:grid;place-items:center;background:#0e1420;border-radius:12px}}.tb{{flex:1;min-width:0}}.tb small{{color:var(--mut)}}.bar{{height:9px;background:#0a0e15;border-radius:99px;overflow:hidden;margin:5px 0}}.bar i{{display:block;height:100%;background:linear-gradient(90deg,#3ddc97,#5aa9ff)}}
.big{{font-size:2.1rem;font-weight:800}}.big small{{font-size:1rem;color:var(--mut)}}.chg{{font-size:.9rem;color:var(--mut);font-weight:500}}.three{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}.three h3{{margin:0 0 4px;font-size:.9rem;color:var(--mut);font-weight:600}}
.cal{{display:grid;grid-auto-flow:column;grid-template-rows:repeat(7,14px);gap:4px;overflow:hidden}}.cal i{{width:14px;height:14px;border-radius:4px}}
ul.q{{list-style:none;margin:0;padding:0}}ul.q li{{display:flex;gap:10px;align-items:baseline;padding:7px 0;border-bottom:1px solid var(--line);flex-wrap:wrap}}ul.q li span{{color:var(--mut);margin-left:auto}}ul.q em{{flex-basis:100%;color:var(--acc);font-style:normal;font-size:.85rem}}
.bonus{{margin-top:12px;padding:10px 14px;border:1px dashed var(--acc);border-radius:12px;background:#221a0a}}.empty{{color:var(--mut)}}.foot{{text-align:center;color:var(--mut);margin:34px 0 10px;font-size:.85rem}}
@media(max-width:700px){{.hero{{grid-template-columns:1fr;text-align:center}}.avatar{{margin:auto}}.rings{{grid-template-columns:1fr 1fr}}.two,.three{{grid-template-columns:1fr}}.lvl{{font-size:4rem}}}}
</style></head><body><main>
<section class="hero">{avatar_block(S["dir"])}<div><span class="tag">STRENGTH QUEST</span><div class="lvl">{lvl}<small> / 50</small></div><div class="rankname">{e(rank)}</div>
<div class="xpbar"><i style="width:{pct:.0f}%"></i></div><div class="mut">{xp:.0f} XP · {"MAX LEVEL" if lvl>=50 else f"{nxt-xp:.0f} XP to Level {lvl+1}"}</div>
<div class="mut sm" style="margin-top:8px">{prof.get("height_cm","?"):g} cm · age {prof.get("age","?")} · report date {S["today"]:%d %b %Y}</div></div></section>
<h2>Your numbers</h2><div class="card rings">{ringhtml}</div>
<h2>The road to Super Soldier <small>you are here</small></h2><div class="card">{journey_svg(lvl, xp, S["xp_for"], ranks)}<p class="mut sm">Level 1 is a beginner who cannot do one push-up. Level 50 is a Super Soldier. The line gets steeper because each level needs more XP.</p></div>
<h2>Ranks</h2><div class="ranks">{rb}</div>
<h2>Strength map <small>% of steps cleared in each area</small></h2><div class="card two"><div>{radar_svg(vals)}</div><div><h3 style="margin-top:0">Last XP</h3><ul class="q">{recent or '<li>No workouts yet</li>'}</ul></div></div>
<h2>Every exercise</h2><div class="tiles">{tiles}</div>
<h2>Body</h2><div class="card three"><div><h3>Weight (kg)</h3>{spark(wt,"#5aa9ff","kg")}</div><div><h3>Body fat (%)</h3>{spark(bf,"#c792ea","%")}</div><div><h3>BMI</h3>{spark(bm,"#3ddc97","")}</div></div>
<h2>Consistency <small>last 12 weeks</small></h2><div class="card">{calendar(st["sessions"], S["today"])}</div>
<h2>Today: {e(w["session"].upper())}</h2><div class="card"><p class="mut sm">{e(w["note"])}</p><ul class="q">{wk}</ul>{bonus}</div>
<div class="foot">Built with Strength Quest · train safe, shoulders first 💪</div></main></body></html>"""
