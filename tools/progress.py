#!/usr/bin/env python3
"""Progress dashboard for the "My Strength Training Progression" project.

Python 3.8+, standard library only.

Reads   goals.json, 04-tracking/workout-log.csv, 04-tracking/tests.csv
Prints  a markdown dashboard. With --write it also saves 04-tracking/DASHBOARD.md.

    python tools/progress.py
    python tools/progress.py --write
    python tools/progress.py --today 2027-01-14 --write
"""
import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

SESSIONS = {"push", "pull", "leg"}
AMBER, RED = 4, 6
TOLERANCE = 0.15  # how far behind the straight line a goal may be and still count as on track


# ----------------------------------------------------------------- helpers
def parse_date(s):
    try:
        return datetime.strptime((s or "").strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def nums(s):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s or "")]


def side_key(s):
    s = norm(s)
    if s in ("l", "left"):
        return "L"
    if s in ("r", "right"):
        return "R"
    return "B"


def fmt(v):
    if v is None:
        return "-"
    return str(int(v)) if float(v).is_integer() else f"{v:.1f}"


def read_csv(path, warnings):
    rows = []
    if not path.exists():
        warnings.append(f"{path.name} not found")
        return rows
    with path.open(newline="", encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.lstrip().startswith("#")]
    for i, row in enumerate(csv.DictReader(lines), start=2):
        d = parse_date(row.get("date"))
        if d is None:
            warnings.append(f"{path.name} row {i}: bad date {row.get('date')!r} (use YYYY-MM-DD); skipped")
            continue
        row["_date"] = d
        rows.append(row)
    return rows


def break_days(cfg):
    days = set()
    for b in cfg.get("planned_breaks", []):
        a, z = parse_date(b.get("from")), parse_date(b.get("to"))
        if a and z:
            d = a
            while d <= z:
                days.add(d)
                d += timedelta(days=1)
    return days


def expected_sessions(start, today, breaks, cycle):
    if today < start:
        return 0
    days, d = 0, start
    while d <= today:
        if d not in breaks:
            days += 1
        d += timedelta(days=1)
    return days * cycle["sessions"] // cycle["days"]


# ----------------------------------------------------------------- tests
def test_series(tests, name):
    out = defaultdict(list)
    for r in tests:
        if norm(r.get("test")) == norm(name):
            v = nums(r.get("value"))
            if v:
                out[side_key(r.get("side"))].append((r["_date"], v[0]))
    for k in out:
        out[k].sort()
    return out


def first_latest(series, side, direction):
    if side == "weaker":
        if "L" not in series or "R" not in series:
            return None, None
        pick = min if direction == "higher" else max
        return (pick(series["L"][0][1], series["R"][0][1]),
                pick(series["L"][-1][1], series["R"][-1][1]))
    s = series.get({"L": "L", "R": "R"}.get(side, "B"))
    if not s:
        return None, None
    return s[0][1], s[-1][1]


def last_test_date(series):
    dates = [v[-1][0] for v in series.values() if v]
    return max(dates) if dates else None


def time_fraction(start, deadline, today):
    total = (deadline - start).days
    if total <= 0:
        return 1.0
    return max(0.0, min(1.0, (today - start).days / total))


def judge(base, cur, target, direction, start, deadline, today, last_tested):
    reached = cur >= target if direction == "higher" else cur <= target
    if reached:
        return "achieved"
    frac = (cur - base) / (target - base) if target != base else 1.0
    if today > deadline:
        return "missed: review"
    status = "on track" if frac >= time_fraction(start, deadline, today) - TOLERANCE else "behind"
    if last_tested and (today - last_tested).days > 28:
        status += " (retest due)"
    return status


def eval_goal(g, ctx):
    start, today, tests = ctx["start"], ctx["today"], ctx["tests"]
    deadline = parse_date(g.get("deadline")) or (start + timedelta(days=84))
    row = {"id": g["id"], "name": g["name"], "deadline": deadline, "unit": g.get("unit", ""),
           "base": None, "now": None, "target": None, "status": ""}
    kind = g["type"]

    if kind == "test":
        direction = g.get("direction", "higher")
        series = test_series(tests, g["test"])
        base, cur = first_latest(series, g.get("side"), direction)
        if g.get("baseline") is not None:
            base = g["baseline"]
        if base is None or cur is None:
            row["status"] = "needs baseline test"
            if g.get("target") is not None:
                row["target"] = g["target"]
            return row
        target = g.get("target")
        if target is None:
            target = base + g.get("target_delta", 0)
        row.update(base=base, now=cur, target=target)
        row["status"] = judge(base, cur, target, direction, start, deadline, today, last_test_date(series))

    elif kind == "gap":
        series = test_series(tests, g["test"])
        if not (series.get("L") and series.get("R")):
            row["status"] = "needs baseline test (both sides)"
            row["target"] = g["target"]
            return row
        base = abs(series["L"][0][1] - series["R"][0][1])
        cl, cr = series["L"][-1][1], series["R"][-1][1]
        cur = abs(cl - cr)
        weaker = "left" if cl < cr else "right" if cr < cl else "equal"
        row.update(base=base, now=cur, target=g["target"])
        row["extra"] = f"L {fmt(cl)} / R {fmt(cr)}, weaker: {weaker}"
        row["status"] = judge(base, cur, g["target"], "lower", start, deadline, today, last_test_date(series))

    elif kind == "adherence":
        exp = ctx["expected"]
        row["target"] = g["target"]
        if exp == 0:
            row["status"] = "not started"
            return row
        pct = min(100.0, 100.0 * ctx["done"] / exp)
        row["now"] = round(pct, 1)
        row["status"] = "on track" if pct >= g["target"] else "behind"
        row["extra"] = f"{ctx['done']} done of {exp} planned so far"

    elif kind == "pain":
        amber, red = ctx["pain_amber_28d"], ctx["pain_red_28d"]
        row["now"] = amber
        row["target"] = g.get("max_amber_28d", 2)
        row["extra"] = f"amber sessions, last 28 days; {red} red"
        if red > g.get("max_red_28d", 0):
            row["status"] = "attention: red pain, see a professional"
        elif amber > g.get("max_amber_28d", 2):
            row["status"] = "attention: too many amber sessions"
        else:
            row["status"] = "on track"
    else:
        row["status"] = f"unknown goal type {kind!r}"
    return row


# ----------------------------------------------------------------- log
def analyse_log(log, start, today):
    sessions = {}
    per_ex = defaultdict(lambda: defaultdict(lambda: [0.0, ""]))
    names = {}
    for r in log:
        d = r["_date"]
        if d > today:
            continue
        s = norm(r.get("session"))
        if s in SESSIONS and d >= start:
            key = (d, s)
            sessions.setdefault(key, {"pain": None, "n": 0})
            sessions[key]["n"] += 1
            p = nums(r.get("pain_0_10"))
            if p:
                cur = sessions[key]["pain"]
                sessions[key]["pain"] = p[0] if cur is None else max(cur, p[0])
        reps = nums(r.get("reps_per_set"))
        if reps and norm(r.get("exercise")):
            k = (norm(r["exercise"]), side_key(r.get("side")))
            names.setdefault(k[0], r["exercise"].strip())
            best = max(reps)
            if best >= per_ex[k][d][0]:
                per_ex[k][d] = [best, (r.get("load") or "").strip()]
    return sessions, per_ex, names


def exercise_rows(per_ex, names):
    out = []
    for (name, side), by_date in sorted(per_ex.items()):
        dates = sorted(by_date)
        vals = [by_date[d][0] for d in dates]
        note = ""
        if len(vals) >= 4 and max(vals[-3:]) <= max(vals[:-3]):
            note = "no new best in the last 3 sessions"
        out.append({"name": names.get(name, name), "side": side if side != "B" else "both", "n": len(vals),
                    "first": vals[0], "best": max(vals), "latest": vals[-1],
                    "load": by_date[dates[-1]][1], "note": note})
    return out


# ----------------------------------------------------------------- report
def build(root, today):
    warnings = []
    cfg = json.loads((root / "goals.json").read_text(encoding="utf-8"))
    start = parse_date(cfg["start_date"])
    cycle = cfg.get("cycle", {"sessions": 3, "days": 4})
    log = read_csv(root / "04-tracking" / "workout-log.csv", warnings)
    tests = [t for t in read_csv(root / "04-tracking" / "tests.csv", warnings) if t["_date"] <= today]
    breaks = break_days(cfg)

    sessions, per_ex, names = analyse_log(log, start, today)
    exp = expected_sessions(start, today, breaks, cycle)
    done = len(sessions)
    window = today - timedelta(days=28)
    amber = sum(1 for (d, _), v in sessions.items() if d > window and v["pain"] is not None and AMBER <= v["pain"] < RED)
    red = sum(1 for (d, _), v in sessions.items() if d > window and v["pain"] is not None and v["pain"] >= RED)
    ctx = {"start": start, "today": today, "tests": tests, "expected": exp, "done": done,
           "pain_amber_28d": amber, "pain_red_28d": red}
    goals = [eval_goal(g, ctx) for g in cfg["goals"]]
    exercises = exercise_rows(per_ex, names)

    last_deadline = max(g["deadline"] for g in goals) if goals else start + timedelta(days=84)
    total_weeks = max(1, -(-(last_deadline - start).days // 7))
    lines = []
    add = lines.append
    add(f"# Progress dashboard: {cfg.get('project', 'Strength training')}")
    add("")
    if today < start:
        add(f"Generated {today}. Starts {start} ({(start - today).days} day(s) to go).")
    else:
        week = (today - start).days // 7 + 1
        add(f"Generated {today} · Week {min(week, total_weeks + 1)} of {total_weeks} · Started {start}")
    add("")

    # alerts
    alerts = []
    if red:
        alerts.append(f"Red pain (6/10 or more) logged in the last 28 days ({red} session(s)). Stop that movement and see a doctor or physiotherapist.")
    if amber > 2:
        alerts.append(f"{amber} amber-pain sessions (4–5/10) in the last 28 days. Modify the painful lift. See a physio if it is not improving in 1–2 weeks.")
    if today >= start and sessions:
        last = max(d for d, _ in sessions)
        if (today - last).days > 7:
            alerts.append(f"Last session logged was {(today - last).days} days ago ({last}).")
    elif today >= start + timedelta(days=7) and not sessions:
        alerts.append("No sessions logged yet. Log your sessions in 04-tracking/workout-log.csv.")
    if exp >= 3 and done / exp < 0.7:
        alerts.append(f"Consistency is {100 * done / exp:.0f}% ({done} of {exp} planned). Look at what is getting in the way before adding anything.")
    for g in goals:
        if g["status"].startswith("behind"):
            alerts.append(f"{g['id']} is behind: {g['name']}. Pick the one most likely cause (effort, consistency, recovery, exercise choice, technique, programming) and change ONE thing.")
        if g["status"].startswith("missed"):
            alerts.append(f"{g['id']} passed its deadline without being reached. Review it with Claude: extend, adjust or replace.")
    for e in exercises:
        if e["note"]:
            alerts.append(f"Stall: {e['name']} ({e['side']}): {e['note']}.")
    add("## Needs attention")
    add("")
    if alerts:
        for a in alerts:
            add(f"- {a}")
    else:
        add("- Nothing flagged.")
    add("")

    add("## Goals")
    add("")
    add("| ID | Goal | Baseline | Now | Target | By | Status |")
    add("|---|---|---|---|---|---|---|")
    for g in goals:
        unit = f" {g['unit']}" if g["unit"] and g["unit"] != "%" else ""
        pct = "%" if g["unit"] == "%" else ""
        now = fmt(g["now"]) + pct if g["now"] is not None else "-"
        tgt = (fmt(g["target"]) + pct + unit) if g["target"] is not None else "-"
        base = fmt(g["base"]) if g["base"] is not None else "-"
        extra = f" ({g['extra']})" if g.get("extra") else ""
        add(f"| {g['id']} | {g['name']} | {base} | {now}{extra} | {tgt} | {g['deadline']} | {g['status']} |")
    add("")

    add("## Consistency and pain")
    add("")
    add(f"- Sessions done: {done}; planned so far: {exp}"
        + (f" ({min(100, 100 * done / exp):.0f}%)" if exp else ""))
    recent = sorted(sessions.items(), reverse=True)[:5]
    if recent:
        add("- Last sessions: " + "; ".join(
            f"{d} {s}" + (f" (pain {fmt(v['pain'])})" if v["pain"] is not None else "") for (d, s), v in recent))
    add(f"- Pain, last 28 days: {amber} amber, {red} red")
    add("")

    add("## Exercises (best clean set per session)")
    add("")
    if exercises:
        add("| Exercise | Side | Sessions | First | Best | Latest | Latest load | Note |")
        add("|---|---|---|---|---|---|---|---|")
        for e in exercises:
            add(f"| {e['name']} | {e['side']} | {e['n']} | {fmt(e['first'])} | {fmt(e['best'])} | {fmt(e['latest'])} | {e['load'] or '-'} | {e['note']} |")
    else:
        add("No exercise rows logged yet.")
    add("")

    upcoming = sorted((g["deadline"], g["id"]) for g in goals
                      if g["deadline"] >= today and not g["status"].startswith("achieved"))
    if upcoming:
        d0 = upcoming[0][0]
        ids = ", ".join(i for d, i in upcoming if d == d0)
        add(f"## Next checkpoint: {d0} ({(d0 - today).days} day(s)): {ids}")
        add("")
        add("Retest the matching baseline tests (04-tracking/baseline-tests.md) a few days before it.")
        add("")
    if warnings:
        add("## Data warnings")
        add("")
        for w in warnings:
            add(f"- {w}")
        add("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="project folder")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD (testing)")
    ap.add_argument("--write", action="store_true", help="also save 04-tracking/DASHBOARD.md")
    args = ap.parse_args()
    root = Path(args.root)
    today = parse_date(args.today) if args.today else date.today()
    if today is None:
        sys.exit("--today must be YYYY-MM-DD")
    try:
        text = build(root, today)
    except FileNotFoundError as e:
        sys.exit(f"Missing file: {e.filename}")
    except (json.JSONDecodeError, KeyError) as e:
        sys.exit(f"Problem in goals.json: {e}")
    print(text)
    if args.write:
        out = root / "04-tracking" / "DASHBOARD.md"
        out.write_text(text + "\n", encoding="utf-8")
        print(f"\nSaved {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
