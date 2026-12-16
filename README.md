# My Strength Training Progression

A training project for building strong, resilient shoulders, traps and upper back (with a weaker left trap in mind), while supporting beginner kickboxing. It holds the plan, the goals, the log and the review habit in one place, so progress is measured instead of guessed.

Coaching is "in the style of, and based on principles taught by" Jeff Cavaliere (Athlean-X), through the strength-coach skill. It is not him, and it is educational coaching, not medical care or diagnosis.

## What is in here

| Path | What it is |
|---|---|
| `CLAUDE.md` | Instructions for Claude: read order, how to use the skill, logging and review rules. Paste it into a Claude Project's instructions, or keep it here for Claude Code. |
| `01-profile.md` | You, your equipment, your shoulder history, your limits and what is out of scope |
| `02-goals.md` + `goals.json` | The 12-week goals, baselines, deadlines and checkpoints. `goals.json` is what the script reads. |
| `03-program/` | The Push, Pull and Leg sessions (45 min each), the weekly cycle and progression rules. `archive/` keeps your old routines. |
| `04-tracking/` | `workout-log.csv`, `tests.csv`, the baseline test protocol, the weekly review template and the generated `DASHBOARD.md` |
| `05-reviews/` | One file per weekly review |
| `tools/progress.py` | Reads the logs and goals and prints the dashboard (Python 3, no installs) |
| `skill/strength-coach/` | A copy of the strength-coach skill, so the project works anywhere |

## Rhythm

1. **Week 1:** run the baseline tests (`04-tracking/baseline-tests.md`) and enter them in `tests.csv`. Then confirm or change the proposed goals in `02-goals.md`.
2. **Every session:** train, then log it (see below). Pain score every time.
3. **Every 7 days:** run `python tools/progress.py --write`, then do the weekly review with Claude. Change ONE thing at most.
4. **Weeks 4, 8, 12:** checkpoint review. Retest the baseline tests and decide: on track, adjust, or reset the goal.

## How to log

Tell Claude: "Log today's push: pike push-up 6/6/5/5 at 3 RIR, pain 1" and it will append the rows. Or add them yourself.

`04-tracking/workout-log.csv`, one row per exercise per session:

```
date,session,exercise,side,load,reps_per_set,rir,pain_0_10,notes
2026-12-17,push,Pike push-up,both,bodyweight,6/6/5/5,2,1,
2026-12-17,push,One-arm KB press,L,12kg KB,8/7/7,2,1,left first
```

- `session` is `push`, `pull`, `leg` or `other`. Only push, pull and leg count toward consistency.
- `side` is `L`, `R` or `both`.
- Write reps per set with slashes (`10/10/9`). For timed holds, write seconds (`40/40/35`).
- `pain_0_10`: 0 is none. Up to 3 is green, 4–5 is amber, 6 and above is red.

`04-tracking/tests.csv` holds the formal test results (see `baseline-tests.md` for test names):

```
date,test,side,value,unit,notes
2026-12-17,paused_shrug_12kg,L,8,reps,
2026-12-17,paused_shrug_12kg,R,11,reps,
```

## Using it with Claude

- **Claude Project (claude.ai):** create a Project named "My Strength Training Progression". Upload these files and paste `CLAUDE.md` into the Project instructions. If the skill is not installed there, upload `skill/strength-coach/` too.
- **Claude Code:** open this folder. `CLAUDE.md` is picked up automatically.
- **Any chat:** upload `CLAUDE.md`, `01-profile.md`, `goals.json` and the last 2 weeks of the log, and say "weekly review".

## Safety

If you get sharp or shooting pain, numbness or tingling, new arm weakness, night pain, or a pop in the shoulder, stop and see a doctor or physiotherapist. If amber pain is not improving after 1–2 weeks of sensible changes, see a physio. Details are in `03-program/overview.md`.
