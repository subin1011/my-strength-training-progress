# Strength Quest (gamified progress)

Level 1 = cannot do one proper push-up. Level 50 = Super Soldier. Every exercise has its own ladder of levels (`data/ladders.json`, edit freely). Clearing a step gives XP. Total XP sets your main level (XP for level n = 85 x (n-1)^1.5).

Multi-user ready: all file access is in `storage.py` (`FileStore`, one folder per user id under `users/`, git-ignored). Use `--user <id>` before the command (default `subin`). A database version only needs a class with the same methods, passed to `set_store()`. Ladders are shared settings in `data/ladders.json`; height, age, start date and breaks live in each user's profile.

Daily use (or just tell Claude what you did):
- `python gamify/gamify.py today` shows today's workout from `03-program` plus your level-up goals
- `python gamify/gamify.py log --done "pushup 5x20; pullup 3x5 rir=2; shrug 3x8 pain=0" --weight 70 --bf 19` logs a workout, updates XP, rewrites `users/<id>/report.html`
- `python gamify/gamify.py baseline --done "pullup@Pull-up 3x5"` records what you can already do (no workout counted)
- `python gamify/gamify.py profile --height-cm 175 --age 30` enables BMI
- `python gamify/gamify.py physique` writes the prompt for your next projected physique picture. Save the result as `gamify/users/<id>/physique/latest.png` and it shows in the report.

Log format: `exercise[@exact step name] SETSxREPS` or `10/10/9`, optional `rir=`, `pain=`, `side=L`. Exercise ids: pushup, pike, kbpress, pullup, row, deadlift, shrug, pistol, split, glute, carry, jump, core, boxing, burpee, run. Seconds for holds and carries, km for running, rounds for boxing.

Safety: pain 4+ on a set gives no level-up for it; pain 6+ gives no XP; a shoulder exercise's progress is held for 14 days after pain 4+.
Body fat milestones (25 down to 12 percent) give bonus XP. The floor is 12 percent on purpose.
