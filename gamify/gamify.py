#!/usr/bin/env python3
"""Strength Quest: levels, XP, daily workout and HTML report. Python 3.8+, standard library only.

  python gamify/gamify.py today                    today's workout
  python gamify/gamify.py log --done "pushup 5x20; pullup 3x5" --weight 70 --bf 18
  python gamify/gamify.py baseline --done "pushup@Push-up 5x10"   set where you start (no workout counted)
  python gamify/gamify.py profile --height-cm 175 --age 30
  python gamify/gamify.py report                   writes gamify/report.html
  python gamify/gamify.py physique                 writes the image prompt for your next physique picture
"""
import argparse, base64, csv, html, json, re, sys
from datetime import date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
from storage import FileStore
store = FileStore()


def set_store(s):
    """Swap the storage backend (for example a database) or switch user."""
    global store
    store = s
PRIORITY = ["pike", "kbpress", "deadlift", "shrug", "pullup", "row", "pushup", "pistol", "split", "glute",
            "carry", "jump", "core", "boxing", "burpee", "run"]
LEVEL_K, MAX_LEVEL = 85, 50  # XP needed for level n = 85 * (n-1)^1.5 (about 29,000 XP for Level 50)


def lad():
    return store.ladders()


def today_d(s=None):
    return datetime.strptime(s, "%Y-%m-%d").date() if s else date.today()


def xp_for_level(n):
    return round(LEVEL_K * (n - 1) ** 1.5)


def level_from_xp(xp):
    n = 1
    while n < MAX_LEVEL and xp >= xp_for_level(n + 1):
        n += 1
    return n


def rank_for(level, ranks):
    r = ranks[0][1]
    for lv, name in ranks:
        if level >= lv:
            r = name
    return r


def rung_xp(k):  # k = 1-based rung number
    return 50 * k


def read_csv(p):
    if not p.exists():
        return []
    with open(p, newline="") as f:
        return list(csv.DictReader(f))


def append_csv(p, cols, rows):
    new = not p.exists() or p.stat().st_size == 0
    with open(p, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})


def profile():
    return store.profile()


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ engine
def resolve_label(ladder, variant):
    labels = list(dict.fromkeys(r[0] for r in ladder["rungs"]))
    v = variant.lower()
    for test in (lambda l: l.lower() == v, lambda l: l.lower().startswith(v), lambda l: v in l.lower()):
        for l in labels:
            if test(l):
                return l
    return None


def find_ladder(L, key):
    key = key.lower().replace("_", "-")
    for lad_ in L["ladders"]:
        if key in (lad_["id"], lad_["name"].lower()):
            return lad_
    return None


def ladder_for_program_name(L, name):
    n = name.lower()
    by_id = {l["id"]: l for l in L["ladders"]}
    for i in PRIORITY:
        if any(k in n for k in by_id[i]["match"]):
            return by_id[i]
    return None


def compute():
    """Replay every logged set in date order. Returns the full game state."""
    L = lad()
    ladders = {l["id"]: l for l in L["ladders"]}
    cleared = {i: 0 for i in ladders}          # rungs cleared per ladder
    clear_date = {}
    xp_events = []                              # (date, xp, why)
    sessions = {}                               # date -> session name
    last_pain = []                              # (date, ladder id, pain)
    rows = sorted(store.log_rows(), key=lambda r: r["date"])
    for r in rows:
        d, ex = r["date"], r["exercise"]
        lad_ = ladders.get(ex)
        sets, reps = int(fnum(r["sets"]) or 0), fnum(r["reps"]) or 0
        pain = int(fnum(r["pain"]) or 0)
        base = r.get("baseline") == "1"
        if not base:
            sessions.setdefault(d, r["session"] or "")
        if lad_ is None:
            if not base and pain < 6:
                xp_events.append((d, 3 * min(sets, 5) * (0.5 if pain >= 4 else 1), f"{ex} (extra work)"))
            continue
        last_pain.append((d, ex, pain))
        rungs = lad_["rungs"]
        label = resolve_label(lad_, r["variant"]) if r["variant"] else None
        if not label:
            c = cleared[ex]
            cands = [rungs[c][0]] if c < len(rungs) else []
            if c > 0:
                cands.append(rungs[c - 1][0])
            for cand in cands:
                if any(x[0] == cand and sets >= x[1] and reps >= x[2] for x in rungs):
                    label = cand
                    break
            label = label or (cands[0] if cands else rungs[-1][0])
        # clearing: highest rung with this label that the sets x reps satisfy (also clears everything below)
        if pain < 4:
            hit = [i for i, x in enumerate(rungs) if x[0] == label and sets >= x[1] and reps >= x[2]]
            if hit and hit[-1] + 1 > cleared[ex]:
                for k in range(cleared[ex] + 1, hit[-1] + 2):
                    xp_events.append((d, rung_xp(k), f"LEVEL UP {lad_['name']}: {rungs[k-1][0]} {rungs[k-1][1]}x{rungs[k-1][2]}"))
                cleared[ex] = hit[-1] + 1
                clear_date[ex] = d
        if not base and pain < 6:
            eq = lad_.get("rep_equiv", 0.2 if lad_["unit"] == "s" else 1)
            idx = cleared[ex]
            v = min(sets, 5) * reps * eq * (1 + 0.08 * idx) * 0.4
            v = min(v, 40) * (0.5 if pain >= 4 else 1)
            xp_events.append((d, round(v), f"{lad_['name']} training"))
    for d in sessions:
        xp_events.append((d, 25, "Workout done"))
    # physique milestones from body fat %
    body = sorted(store.body_rows(), key=lambda r: r["date"])
    phys = 0
    for b in body:
        bf = fnum(b.get("bf_pct"))
        if bf is None:
            continue
        n = sum(1 for t in L["physique_bf_targets"] if bf <= t)
        while phys < n:
            phys += 1
            xp_events.append((b["date"], rung_xp(phys), f"PHYSIQUE milestone: body fat {L['physique_bf_targets'][phys-1]}% or lower"))
    xp_events.sort(key=lambda e: e[0])
    total = sum(e[1] for e in xp_events)
    return dict(L=L, ladders=ladders, cleared=cleared, clear_date=clear_date, events=xp_events, total=total,
                level=level_from_xp(total), sessions=sessions, body=body, phys=phys, last_pain=last_pain)


def streak(sessions, today):
    """Weeks-style streak: consecutive days with no gap longer than 2 days, ending now."""
    ds = sorted(datetime.strptime(d, "%Y-%m-%d").date() for d in sessions)
    if not ds or (today - ds[-1]).days > 2:
        return 0
    n = 1
    for a, b in zip(ds[-2::-1], ds[::-1]):
        if (b - a).days <= 2:
            n += 1
        else:
            break
    return n


def next_goal(st, lid):
    lad_ = st["ladders"][lid]
    c = st["cleared"][lid]
    return lad_["rungs"][c] if c < len(lad_["rungs"]) else None


def shoulder_hold(st, today):
    for d, ex, p in st["last_pain"]:
        if st["ladders"][ex].get("shoulder") and p >= 4 and (today - datetime.strptime(d, "%Y-%m-%d").date()).days <= 14:
            return True
    return False


# ------------------------------------------------------------------ workout generator
def parse_program(name):
    txt = (ROOT / "03-program" / f"{name}.md").read_text()
    wu = re.search(r"\*\*Warm-up[^*]*\*\*:?\s*(.+)", txt)
    rows = []
    for ln in txt.splitlines():
        if not ln.startswith("|"):
            continue
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        if len(c) >= 6 and re.match(r"^(\*\*)?([A-E]\d?\s|Finisher)", c[0]):
            rows.append(dict(name=c[0].replace("**", ""), sets=c[1], tempo=c[2], rest=c[3], rir=c[4], why=c[5],
                             prog=c[6] if len(c) > 6 else ""))
    return dict(warmup=wu.group(1).strip() if wu else "", rows=rows)


def session_for(d):
    g = dict(json.load(open(ROOT / "goals.json")), **{k: v for k, v in profile().items() if k in ("start_date", "planned_breaks")})
    start = datetime.strptime(g["start_date"], "%Y-%m-%d").date()
    breaks = [(datetime.strptime(b["from"], "%Y-%m-%d").date(), datetime.strptime(b["to"], "%Y-%m-%d").date()) for b in g.get("planned_breaks", [])]
    if d < start:
        return "push", f"Your plan starts {start:%a %d %b}. Here is the first workout."
    for a, b in breaks:
        if a <= d <= b:
            return "rest", "Planned break. Rest and enjoy it. Streak is safe."
    n = sum(1 for i in range((d - start).days) if not any(a <= start + timedelta(i) <= b for a, b in breaks))
    return ["push", "pull", "leg", "rest"][n % 4], ""


def build_workout(d, st, override=None):
    sess, note = session_for(d)
    sess = override or sess
    out = dict(date=d.isoformat(), session=sess, note=note, items=[], warmup="", bonus=None)
    cond = {"push": "boxing", "pull": "burpee", "leg": "run", "rest": "core"}[sess]
    if sess == "rest":
        out["note"] = out["note"] or "Rest day. Walk, stretch, sleep well. Optional bonus quest below."
    else:
        prog = parse_program(sess)
        out["warmup"] = prog["warmup"]
        hold = shoulder_hold(st, d)
        for r in prog["rows"]:
            ladder = ladder_for_program_name(st["L"], r["name"])
            item = dict(r)
            if ladder:
                c = st["cleared"][ladder["id"]]
                ng = next_goal(st, ladder["id"])
                item.update(ladder=ladder["id"], ladder_name=ladder["name"], level=c + 1, total=len(ladder["rungs"]))
                if ng:
                    item["goal"] = f"{ng[0]}: {ng[1]} x {ng[2]}{'s' if ladder['unit']=='s' else ''}"
                    item["hold"] = bool(ladder.get("shoulder") and hold)
                else:
                    item["goal"] = "MAX LEVEL. Keep it crisp."
            out["items"].append(item)
    b = st["ladders"][cond]
    ng = next_goal(st, cond)
    if ng:
        out["bonus"] = dict(name=b["name"], goal=f"{ng[0]}: {ng[1]} x {ng[2]} {b['unit']}", id=cond)
    return out


def print_workout(w):
    print(f"\nWORKOUT FOR {w['date']}: {w['session'].upper()}")
    if w["note"]:
        print(w["note"])
    if w["warmup"]:
        print("Warm-up:", w["warmup"])
    for it in w["items"]:
        print(f"\n  {it['name']}  |  {it['sets']}  |  tempo {it['tempo']}  |  rest {it['rest']}")
        if it.get("goal"):
            lock = "  (HOLD: shoulder was sore recently, do not push progress)" if it.get("hold") else ""
            print(f"     Level {it['level']}/{it['total']+1}. Level-up goal: {it['goal']}{lock}")
    if w["bonus"]:
        print(f"\n  BONUS QUEST ({w['bonus']['name']}): {w['bonus']['goal']}")
    print("\nWhen done, log it:  python gamify/gamify.py log --done \"pushup 5x12; pullup 3x5\" --weight __ --bf __")


# ------------------------------------------------------------------ logging
def parse_done(s):
    L = lad()
    items, warns = [], []
    for part in re.split(r"[;\n]", s):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^([\w\-]+)(?:@(\"[^\"]+\"|\S+))?\s*(.*)$", part)
        ex, var, rest = m.group(1), (m.group(2) or "").strip('"'), m.group(3)
        ld = find_ladder(L, ex)
        key = ld["id"] if ld else ex
        sr = re.search(r"(\d+)\s*[x×]\s*(\d+(?:\.\d+)?)", rest)
        sl = re.search(r"\b\d+(?:\.\d+)?(?:/\d+(?:\.\d+)?)+\b", rest)
        if sr:
            sets, reps = int(sr.group(1)), float(sr.group(2))
        elif sl:
            v = [float(x) for x in sl.group(0).split("/")]
            sets, reps = len(v), min(v)
        else:
            warns.append(f"Could not read sets x reps in '{part}'. Use e.g. 5x10 or 10/10/9.")
            continue
        g = lambda k: (re.search(k + r"\s*=\s*(\d+)", rest) or [None, ""])[1]
        side = (re.search(r"side\s*=\s*([LRB])", rest, re.I) or [None, ""])[1].upper()
        items.append(dict(exercise=key, variant=var, sets=sets, reps=int(reps) if reps == int(reps) else reps,
                          rir=g("rir"), pain=g("pain") or "0", side=side))
        if not ld:
            warns.append(f"'{ex}' is not on a level ladder, so it only earns small extra-work XP.")
    return items, warns


def cmd_log(a, baseline=False):
    d = today_d(a.date)
    before = compute()
    items, warns = parse_done(a.done or "")
    sess = a.session or session_for(d)[0]
    rows = [dict(i, date=d.isoformat(), session=sess, baseline="1" if baseline else "", notes=a.notes or "") for i in items]
    store.add_log(rows)
    if a.weight or a.bf:
        h = fnum(profile().get("height_cm"))
        w = fnum(a.weight)
        bmi = round(w / (h / 100) ** 2, 1) if (w and h) else ""
        store.add_body([dict(date=d.isoformat(), weight_kg=a.weight or "", bf_pct=a.bf or "", bmi=bmi)])
        if w and not h:
            warns.append("Height not saved yet, so BMI is blank. Run: profile --height-cm 175")
    after = compute()
    for w_ in warns:
        print("Note:", w_)
    gained = after["total"] - before["total"]
    print(f"\n+{gained:.0f} XP.  Total {after['total']:.0f} XP.  Level {before['level']} -> {after['level']}  ({rank_for(after['level'], after['L']['ranks'])})")
    for e in after["events"]:
        if e[0] == d.isoformat() and e[2].startswith(("LEVEL UP", "PHYSIQUE")):
            print("  🎉", e[2], f"(+{e[1]} XP)")
    if after["level"] > before["level"]:
        print(f"  ⬆️  OVERALL LEVEL UP! You are now Level {after['level']}.")
    if any(int(r["pain"] or 0) >= 4 for r in rows):
        print("  ⚠️  Pain 4+ logged: no level-up credit for that set. Follow the pain traffic light in 03-program/overview.md.")
    cmd_report(a, quiet=True)


# ------------------------------------------------------------------ physique
STAGES = [(1, "untrained, soft, narrow shoulders"), (10, "slim with early muscle definition"), (20, "lean and athletic, visible shoulders and arms"),
          (30, "clearly muscular, defined chest, shoulders and back, V-taper"), (40, "very athletic combat-fit build, low body fat, dense traps and shoulders"),
          (50, "'super soldier' build: lean, powerful, broad traps and shoulders, visible abs, athletic not bodybuilder")]


def cmd_physique(a):
    st = compute()
    p = profile()
    body = [b for b in st["body"] if b.get("weight_kg")]
    last = body[-1] if body else {}
    nxt = min(st["level"] + 5, MAX_LEVEL)
    stage = [s for lv, s in STAGES if nxt >= lv][-1]
    bf = fnum(last.get("bf_pct"))
    tbf = None if bf is None else max(bf - 3, 12)
    prompt = (f"Photorealistic full-body photo of the same man as in the reference photo, same face, same skin tone, same hair, same height "
              f"({p.get('height_cm','?')} cm), standing relaxed in front view in plain gym clothing and good natural light. Show the realistic "
              f"result of about 3 to 6 more months of training: {stage}, body weight about {last.get('weight_kg','?')} kg"
              f"{'' if tbf is None else f', body fat about {tbf:.0f} percent'}. Keep proportions believable for a natural athlete. "
              "No exaggeration, no filters, no text.")
    out = store.physique_dir() / "next-prompt.txt"
    out.write_text(prompt)
    print(prompt)
    print("\nSaved. Give this prompt plus your latest photo to Claude to make the image. Save it as gamify/users/<you>/physique/avatar.png (anime) or latest.png to show it in the report.")


# ------------------------------------------------------------------ report
def line_svg(points, color, unit, w=420, h=130):
    pts = [(datetime.strptime(d, "%Y-%m-%d").toordinal(), v) for d, v in points if v is not None]
    if len(pts) < 2:
        return f'<div class="empty">{"Log at least 2 days to see the trend." if pts else "No data yet."}{(" Latest: %s %s" % (pts[0][1], unit)) if pts else ""}</div>'
    x0, x1 = pts[0][0], pts[-1][0]
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    pad = (hi - lo) * 0.2 or 1
    lo, hi = lo - pad, hi + pad
    X = lambda x: 10 + (x - x0) / ((x1 - x0) or 1) * (w - 20)
    Y = lambda v: h - 18 - (v - lo) / (hi - lo) * (h - 34)
    path = " ".join(f"{X(x):.1f},{Y(v):.1f}" for x, v in pts)
    dots = "".join(f'<circle cx="{X(x):.1f}" cy="{Y(v):.1f}" r="3.5" fill="{color}"><title>{date.fromordinal(x)}: {v} {unit}</title></circle>' for x, v in pts)
    return (f'<svg viewBox="0 0 {w} {h}" role="img"><polyline points="{path}" fill="none" stroke="{color}" stroke-width="2.5" stroke-linejoin="round"/>{dots}'
            f'<text x="10" y="{h-3}" class="ax">{date.fromordinal(x0)}</text><text x="{w-10}" y="{h-3}" text-anchor="end" class="ax">{date.fromordinal(x1)}</text>'
            f'<text x="{w-10}" y="14" text-anchor="end" class="ax">Now: {pts[-1][1]} {unit}</text></svg>')


def cmd_report(a, quiet=False):
    import report
    st = compute()
    today = today_d(getattr(a, "date", None))
    S = dict(st=st, today=today, workout=build_workout(today, st), streak=streak(st["sessions"], today), profile=profile(),
             xp_for=xp_for_level, rank=rank_for(st["level"], st["L"]["ranks"]), f=fnum, dir=store.dir)
    store.report_path().write_text(report.render(S))
    if getattr(a, "png", False):
        import subprocess
        png = store.report_path().with_suffix(".png")
        subprocess.run(["google-chrome", "--headless", "--no-sandbox", "--hide-scrollbars", f"--screenshot={png}", "--window-size=1040,4200", store.report_path().as_uri()], capture_output=True)
        print("Wrote", png)
    if not quiet:
        print("Wrote", store.report_path())


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--user", default="subin", help="user id (default: subin); put it before the command")
    sp = ap.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("today"); t.add_argument("--date"); t.add_argument("--session", choices=["push", "pull", "leg", "rest"])
    for n in ("log", "baseline"):
        l = sp.add_parser(n); l.add_argument("--date"); l.add_argument("--done", required=True); l.add_argument("--session")
        l.add_argument("--weight"); l.add_argument("--bf"); l.add_argument("--notes")
    pr = sp.add_parser("profile"); pr.add_argument("--height-cm", type=float); pr.add_argument("--age", type=int)
    for n in ("report", "physique"):
        r = sp.add_parser(n); r.add_argument("--date")
        if n == "report": r.add_argument("--png", action="store_true", help="also save a PNG to share")

    a = ap.parse_args()
    set_store(FileStore(a.user))
    if a.cmd == "today":
        print_workout(build_workout(today_d(a.date), compute(), a.session))
    elif a.cmd == "log":
        cmd_log(a)
    elif a.cmd == "baseline":
        cmd_log(a, baseline=True)
    elif a.cmd == "profile":
        p = profile()
        if a.height_cm: p["height_cm"] = a.height_cm
        if a.age: p["age"] = a.age
        store.save_profile(p); print(p)
    elif a.cmd == "report":
        cmd_report(a)
    elif a.cmd == "physique":
        cmd_physique(a)


if __name__ == "__main__":
    main()
