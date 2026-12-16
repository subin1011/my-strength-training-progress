# Goals (12 weeks)

**Status: PROPOSED.** These are starting targets, not promises. Week 1 is for baseline tests. After that, confirm or change each goal with Claude, record any change in the changelog, and keep `goals.json` in step.

- Start date: 2026-12-17 (edit if you start another day)
- Week 4 checkpoint: 2027-01-14
- Week 8 checkpoint: 2027-02-11
- Week 12 finish: 2027-03-11
- Planned break: 2026-12-25 to 2026-12-27 (does not count against consistency)

## The goals

| ID | Goal | Measure (how it is tracked) | Baseline | Target | By | Why it matters |
|---|---|---|---|---|---|---|
| G1 | Close the left/right trap gap | `paused_shrug_12kg`: left vs right max clean reps, 2 s hold, 3 s lowering | Test in week 1 | Gap of 1 rep or less | Week 8 | Your working assumption is a weaker left trap. This is the direct test. |
| G2 | Stronger pull-ups | `pullup_max`: strict reps, full hang, shoulder blades down first | Test in week 1 | Baseline + 3 reps | Week 12 | Lower traps and lats under load. Left-side lag shows up here. |
| G3 | Stronger overhead pushing | `pike_pushup_max`: clean reps at 3-1-1 tempo | Test in week 1 (working sets are 4–6 now) | Baseline + 2 reps | Week 8 | Overhead strength depends on traps and serratus rotating the shoulder blade |
| G4 | Less shoulder fatigue in kickboxing | `shadowbox_fatigue_round3`: rate shoulder fatigue 0–10 after round 3 of 3-minute shadow-boxing | Test in week 1 | 5 or lower | Week 8 | Your stated reason for wanting strong shoulders |
| G5 | More rounds before the shoulders fade | `shadowbox_rounds_ok`: rounds you finish with fatigue 6 or less | Test in week 1 | 5 rounds | Week 12 | Endurance you can feel in the ring |
| G6 | Stronger single-leg squat | `pistol_squat`: clean reps per leg, weaker leg counts | Test in week 1 (about 5 per set now) | Baseline + 3 reps | Week 12 | Leg strength for kickboxing, and it exposes left/right differences |
| G7 | Show up | Push, pull and leg sessions logged, as a share of 3 per 4 days | | 85% or more | Week 12 | Plans only work when they are done |
| G8 | Keep the shoulder calm | Logged pain scores: at most 2 amber (4–5) sessions in any 28 days and no red (6+) | | Within limits | Week 12 | Strength is built by training consistently without setbacks |

## How the goals will be checked

- `python tools/progress.py` compares each goal's current value with a straight line from baseline to target. If you are more than about 15% of the way behind where the date says you should be, the status is "behind".
- At weeks 4, 8 and 12, retest, then decide: on track, adjust the plan, or change the goal. See `CLAUDE.md`.
- If a goal is behind, change one thing and check again in 2–3 weeks. The skill's plateau checklist is the guide.
- Never trade pain for a goal. Amber or red pain overrides every target in this file.

## Changelog

| Date | Change | Reason |
|---|---|---|
| 2026-12-16 | Proposed the first set of goals (G1–G8) | Created the project |
