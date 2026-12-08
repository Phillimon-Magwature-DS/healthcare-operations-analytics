"""Rebuild the simulated inventory audit, backtest and offline dashboard."""
import csv
import json
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
POLICIES = ("Historical gap", "Stock value", "Rotation")
BUDGETS = (10, 20, 30, 40)
N_ITEMS = 100


def simulate(db):
    rng = random.Random(2407)
    db.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE items(sku INTEGER PRIMARY KEY, supply_group TEXT NOT NULL,
                           cost_cents INTEGER NOT NULL CHECK(cost_cents > 0));
        CREATE TABLE audits(week INTEGER CHECK(week BETWEEN 1 AND 52),
            sku INTEGER REFERENCES items, book_units INTEGER NOT NULL CHECK(book_units >= 0),
            physical_units INTEGER NOT NULL CHECK(physical_units >= 0),
            PRIMARY KEY(week, sku));
    """)
    groups = ["Stationery", "Cleaning", "Packaging", "Linen", "Maintenance"]
    for sku in range(1, N_ITEMS + 1):
        cost = rng.randint(100, 3600)
        typical_stock = rng.randint(12, 200)
        frequency = rng.betavariate(1.4, 4)
        severity = rng.randint(2, 16)
        db.execute("INSERT INTO items VALUES(?,?,?)", (sku, groups[(sku-1) % 5], cost))
        for week in range(1, 53):
            book = max(1, round(typical_stock * rng.uniform(.7, 1.3)))
            # A small subset changes handling pattern after midyear.
            rate = min(.85, frequency + (.25 if week > 26 and sku % 9 == 0 else 0))
            delta = rng.choice((-1, 1)) * rng.randint(1, severity) if rng.random() < rate else 0
            db.execute("INSERT INTO audits VALUES(?,?,?,?)",
                       (week, sku, book, max(0, book + delta)))


def export(name, headers, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def evaluate(db):
    weekly = []
    for budget in BUDGETS:
        rows = db.execute("""
            SELECT week, SUM(gap_cents),
              SUM(CASE WHEN historical_gap <= :budget THEN gap_cents ELSE 0 END),
              SUM(CASE WHEN stock_value <= :budget THEN gap_cents ELSE 0 END),
              SUM(CASE WHEN ((sku - 1 - ((week-27)*:budget % :n) + :n) % :n)
                              < :budget THEN gap_cents ELSE 0 END)
            FROM evaluation GROUP BY week ORDER BY week
        """, {"budget": budget, "n": N_ITEMS}).fetchall()
        assert len(rows) == 26
        for week, total, *found in rows:
            for policy, cents in zip(POLICIES, found):
                assert 0 <= cents <= total
                weekly.append((budget, week, policy, cents, total))
    return weekly


def main():
    OUT.mkdir(exist_ok=True)
    with sqlite3.connect(":memory:") as db:
        simulate(db)
        db.executescript((ROOT / "policies.sql").read_text())
        assert db.execute("SELECT COUNT(*) FROM audits").fetchone()[0] == 5200
        assert db.execute("SELECT COUNT(*) FROM training WHERE weeks=26").fetchone()[0] == N_ITEMS
        assert db.execute("SELECT COUNT(*) FROM evaluation").fetchone()[0] == 2600
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        for table in ("items", "audits", "priorities"):
            cursor = db.execute(f"SELECT * FROM {table} ORDER BY 1,2")
            export(table + ".csv", [c[0] for c in cursor.description], cursor)
        weekly = evaluate(db)
    export("weekly.csv", ["budget", "week", "policy", "found_cents", "total_cents"], weekly)
    summary = []
    for budget in BUDGETS:
        for policy in POLICIES:
            rows = [r for r in weekly if r[0] == budget and r[2] == policy]
            found, total = sum(r[3] for r in rows), sum(r[4] for r in rows)
            summary.append(dict(budget=budget, policy=policy, found_usd=found/100,
                                total_usd=total/100, capture_pct=round(100*found/total, 2)))
    export("summary.csv", summary[0].keys(), [r.values() for r in summary])
    template = (ROOT / "dashboard.template.html").read_text(encoding="utf-8")
    (OUT / "dashboard.html").write_text(template.replace("__RESULTS__", json.dumps(summary)),
                                        encoding="utf-8")
    for row in summary:
        if row["budget"] == 20:
            print(row)


if __name__ == "__main__":
    main()
