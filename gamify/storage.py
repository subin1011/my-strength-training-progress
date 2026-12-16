"""Storage layer. Everything that touches files lives here, so it can be swapped for a database later.

Each user has an id. Today the data lives in gamify/users/<user_id>/ (git-ignored).
Shared settings (the level ladders) live in gamify/data/ladders.json.
To move to a database, write a class with the same methods as FileStore and pass it to gamify.set_store().
"""
import csv, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOG_COLS = ["date", "session", "exercise", "variant", "sets", "reps", "rir", "pain", "side", "baseline", "notes"]
BODY_COLS = ["date", "weight_kg", "bf_pct", "bmi"]


class FileStore:
    def __init__(self, user_id="subin", root=HERE):
        self.user_id = user_id
        self.root = Path(root)
        self.dir = self.root / "users" / user_id
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "photos").mkdir(exist_ok=True)

    # shared config
    def ladders(self):
        return json.load(open(self.root / "data" / "ladders.json"))

    # user profile (height, age, program start, breaks, ...)
    def profile(self):
        p = self.dir / "profile.json"
        return json.load(open(p)) if p.exists() else {}

    def save_profile(self, prof):
        json.dump(prof, open(self.dir / "profile.json", "w"), indent=1)

    # workout log and body log
    def _read(self, name):
        p = self.dir / name
        if not p.exists():
            return []
        with open(p, newline="") as f:
            return list(csv.DictReader(f))

    def _append(self, name, cols, rows):
        p = self.dir / name
        new = not p.exists() or p.stat().st_size == 0
        with open(p, "a", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            if new:
                w.writeheader()
            for r in rows:
                w.writerow({c: r.get(c, "") for c in cols})

    def log_rows(self):
        return self._read("log.csv")

    def add_log(self, rows):
        self._append("log.csv", LOG_COLS, rows)

    def body_rows(self):
        return self._read("body.csv")

    def add_body(self, rows):
        self._append("body.csv", BODY_COLS, rows)

    # outputs
    def report_path(self):
        return self.dir / "report.html"

    def physique_dir(self):
        d = self.dir / "physique"
        d.mkdir(exist_ok=True)
        return d
