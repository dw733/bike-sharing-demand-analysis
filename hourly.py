"""Verify the UCI archive, reconcile hourly totals against daily data and aggregate in SQLite."""

from pathlib import Path
import csv, hashlib, sqlite3, json, sys, zipfile, io
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def run(path=None):
    raw = (
        Path(path).read_bytes()
        if path
        else urlopen(
            "https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip",
            timeout=90,
        ).read()
    )
    if (
        hashlib.sha256(raw).hexdigest()
        != "b70182d0d0508e9abbb79306ce5c0cec34869000f8220175ac83d11dbe845401"
    ):
        raise ValueError("UCI archive changed")
    with zipfile.ZipFile(io.BytesIO(raw)) as z, sqlite3.connect(":memory:") as db:
        rows = csv.DictReader(io.StringIO(z.read("hour.csv").decode()))
        db.execute(
            "CREATE TABLE rides(day TEXT, weekday INTEGER, hour INTEGER, rides INTEGER, PRIMARY KEY(day,hour))"
        )
        db.executemany(
            "INSERT INTO rides VALUES (?,?,?,?)",
            ((r["dteday"], r["weekday"], r["hr"], r["cnt"]) for r in rows),
        )
        with (ROOT / "data/day.csv").open() as f:
            daily = {r["dteday"]: int(r["cnt"]) for r in csv.DictReader(f)}
        if dict(db.execute("SELECT day,sum(rides) FROM rides GROUP BY day")) != daily:
            raise ValueError("Hourly totals disagree")
        result = db.execute(
            """WITH totals AS (SELECT weekday, hour, count(*) as n, avg(rides) as mean FROM rides GROUP BY weekday,hour)
        SELECT weekday,hour,n,round(mean,2),rank() OVER (PARTITION BY weekday ORDER BY mean) FROM totals ORDER BY weekday,hour"""
        ).fetchall()
        (ROOT / "hourly.json").write_text(json.dumps(result))


if __name__ == "__main__":
    run(*sys.argv[1:])
