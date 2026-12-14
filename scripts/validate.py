"""Accuracy checks: recompute key numbers straight from the raw Excel file with pandas
and confirm the SQLite database (and therefore the SQL queries and Power BI model)
returns the same values. Exits with code 1 if any check fails.

Usage:
    python scripts/validate.py
"""
from pathlib import Path
import sqlite3
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
raw = pd.read_excel(ROOT / "nba_final (1) (1).xlsx")
con = sqlite3.connect(ROOT / "nba.db")


def q(sql: str):
    return con.execute(sql).fetchall()


checks = []


def check(name: str, expected, actual, tol: float = 1e-6) -> None:
    if isinstance(expected, float) or isinstance(actual, float):
        ok = abs(float(expected) - float(actual)) <= tol
    else:
        ok = expected == actual
    checks.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: expected {expected}, got {actual}")


# 1. Completeness: no rows lost or duplicated on load
check("Row count matches raw file", len(raw), q("SELECT COUNT(*) FROM fact_player_season")[0][0])
check("Distinct players", raw["Player_ID"].nunique(), q("SELECT COUNT(*) FROM dim_player")[0][0])
for season, n in raw["Season"].value_counts().sort_index().items():
    got = q(f"""SELECT COUNT(*) FROM fact_player_season f JOIN dim_season s USING (season_id)
                WHERE s.season_label = '{season}'""")[0][0]
    check(f"Rows in season {season}", int(n), got)

# 2. Referential integrity: every fact row joins to every dimension
check("Orphan foreign keys", 0, len(q("PRAGMA foreign_key_check")))
check("Rows surviving all joins", len(raw), q("""
    SELECT COUNT(*) FROM fact_player_season f
    JOIN dim_player p USING (player_id) JOIN dim_season s USING (season_id)
    JOIN dim_team t USING (team_id)""")[0][0])

# 3. Totals reconcile with the source
check("Total season points (PPG x G)", round(float((raw["PTS"] * raw["G"]).sum()), 4),
      round(q("SELECT SUM(points_per_game * games) FROM fact_player_season")[0][0], 4), tol=1e-3)
check("All-Star selections", int((raw["Play"] == "Yes").sum()),
      q("SELECT SUM(all_star) FROM fact_player_season")[0][0])
check("Missing salaries kept as NULL (not 0)", int(raw["Salary"].isna().sum()),
      q("SELECT COUNT(*) FROM fact_player_season WHERE salary IS NULL")[0][0])

# 4. Query logic matches an independent pandas calculation
for flag, label in [("Yes", 1), ("No", 0)]:
    check(f"Avg PPG, all_star={label}", round(raw.loc[raw["Play"] == flag, "PTS"].mean(), 6),
          round(q(f"SELECT AVG(points_per_game) FROM fact_player_season WHERE all_star={label}")[0][0], 6))
top = raw.sort_values("PTS", ascending=False).iloc[0]
check("Top scorer overall (spot check)", (top["Player.x"], top["Season"], float(top["PTS"])),
      tuple(q("""SELECT p.player_name, s.season_label, f.points_per_game
                 FROM fact_player_season f JOIN dim_player p USING (player_id)
                 JOIN dim_season s USING (season_id)
                 ORDER BY f.points_per_game DESC LIMIT 1""")[0]))

# 5. Edge cases and business rules
check("Games started never exceeds games", 0,
      q("SELECT COUNT(*) FROM fact_player_season WHERE games_started > games")[0][0])
check("FG% between 0 and 1 (NULLs allowed)", 0,
      q("SELECT COUNT(*) FROM fact_player_season WHERE fg_pct < 0 OR fg_pct > 1")[0][0])
check("Ballot conference spelling cleaned ('Est' -> 'East')", 0,
      q("SELECT COUNT(*) FROM fact_player_season WHERE ballot_conference NOT IN ('East','West')")[0][0])

print(f"\n{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
