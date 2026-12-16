# Baseline tests (week 1, then retest at weeks 4, 8 and 12)

Do these after a normal warm-up, on fresh days, with good form. Stop a test the moment form changes. These are "clean reps", not grinding reps. Do not do overhead or pull-up tests when the shoulder is amber or red that day. Skip the test and log the pain score.

Spread them across your first week so nothing is tested tired:
- Day of your first Push session: tests 1, 3 (before the session)
- Day of your first Pull session: tests 2, 4 (before the session)
- Day of your first Leg session: test 5
- A kickboxing day (or any day): test 6, 7

Enter each result in `tests.csv` as `date,test,side,value,unit,notes`.

| # | Test name (use exactly) | Protocol | Side | Unit |
|---|---|---|---|---|
| 1 | `paused_shrug_12kg` | Standing, 12 kg KB in one hand. Shrug straight up, hold 2 s at the top, lower over 3 s. Count only reps with the full hold and full lowering. Stop when the hold or height drops. Left first, rest 2 minutes, then right. | L and R | reps |
| 2 | `pullup_max` | Strict pull-up from a full hang. Start each rep by pulling the shoulder blades down, chin over the bar, 3 s down. Stop 1 rep before your form changes. | both | reps |
| 3 | `pike_pushup_max` | Pike push-up, hands on the floor, 3 s down, 1 s pause, press up. Stop 1 rep before your form changes. Never grind. | both | reps |
| 4 | `kb_press_12kg` | One-arm 12 kg KB press, left first then right. Stop 1 rep before form changes. | L and R | reps |
| 5 | `pistol_squat` | Pistol squat to the bench, clean reps per leg. | L and R | reps |
| 6 | `shadowbox_fatigue_round3` | Three 3-minute rounds of shadow-boxing at your normal pace, 1 minute rest. Right after round 3, rate shoulder fatigue 0–10 (0 none, 10 cannot lift the arms). | both | /10 |
| 7 | `shadowbox_rounds_ok` | Keep going with 3-minute rounds and 1 minute rest. Count the rounds you finish while your shoulder fatigue is 6 or lower (including the first 3). Cap at 6 rounds for the test. | both | rounds |

## Optional extras

| Test name | Protocol | Unit |
|---|---|---|
| `guard_hold_seconds` | Kickboxing stance, hands at the chin, elbows in. Hold until the guard drops or you shrug. | seconds |
| `pain_overhead` | Pain 0–10 on the pike push-up or KB press | /10 |
| `pain_pullup` | Pain 0–10 on pull-ups | /10 |
| `photo_back` | Note the file name of a photo or video from behind (relaxed stand, and the top of a pull-up). Compare left and right shoulder height. Record the file name in notes. | n/a |

## Notes on reading results

- A single test is noisy. A change of 1 rep is not a trend. Look at the direction over weeks.
- A bigger left/right gap on the shrug (G1) is expected if the left trap is weaker. If the right is weaker, say so. The plan adapts to the data, not the other way round.
- If the same side hurts on a test, stop and use the pain traffic light in `03-program/overview.md`.
