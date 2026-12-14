"""Build a SQLite star schema (nba.db) and Power BI CSVs from the raw NBA workbook.

Usage:
    python scripts/build_database.py

Reads:  nba_final (1) (1).xlsx   (1,408 player-seasons, 2016-17 to 2018-19)
Writes: nba.db                    (SQLite database)
        powerbi/data/*.csv        (the same tables, for Power BI Desktop)
"""
from pathlib import Path
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "nba_final (1) (1).xlsx"
DB = ROOT / "nba.db"
CSV_DIR = ROOT / "powerbi" / "data"

# Official conference for each franchise in 2016-2019. The raw "Conference"
# column is the All-Star ballot conference of the player, which differs from
# the final team for traded players, so team conference is set here instead.
WEST = {"DAL", "DEN", "GSW", "HOU", "LAC", "LAL", "MEM", "MIN", "NOP", "OKC",
        "PHO", "POR", "SAC", "SAS", "UTA"}


def main() -> None:
    raw = pd.read_excel(RAW)

    # --- dimensions -------------------------------------------------------
    seasons = sorted(raw["Season"].unique())
    dim_season = pd.DataFrame({
        "season_id": range(1, len(seasons) + 1),
        "season_label": seasons,
        "start_year": [int(s[:4]) for s in seasons],
    })

    teams = sorted(raw["Tm"].unique())
    dim_team = pd.DataFrame({
        "team_id": range(1, len(teams) + 1),
        "team_code": teams,
        "conference": ["West" if t in WEST else "East" for t in teams],
    })

    dim_player = (raw[["Player_ID", "Player.x"]].drop_duplicates()
                  .rename(columns={"Player_ID": "player_id", "Player.x": "player_name"})
                  .sort_values("player_id").reset_index(drop=True))

    # --- fact -------------------------------------------------------------
    fact = raw.merge(dim_season, left_on="Season", right_on="season_label") \
              .merge(dim_team, left_on="Tm", right_on="team_code")
    fact = pd.DataFrame({
        "player_id": fact["Player_ID"],
        "season_id": fact["season_id"],
        "team_id": fact["team_id"],
        "position": fact["Pos1"],
        "role": fact["Role"],
        "age": fact["Age"],
        "games": fact["G"],
        "games_started": fact["GS"],
        "minutes_per_game": fact["MP"],
        "points_per_game": fact["PTS"],
        "assists_per_game": fact["AST"],
        "rebounds_per_game": fact["TRB"],
        "fg_made_per_game": fact["FG"],
        "fg_att_per_game": fact["FGA"],
        "fg_pct": fact["FG."],
        "three_pct": fact["X3P."],
        "ft_pct": fact["FT."],
        "salary": fact["Salary"],
        "fan_votes": fact["Fvot"],
        "ballot_conference": fact["Conference"].replace({"Est": "East"}),
        "all_star": (fact["Play"] == "Yes").astype(int),
    })

    # --- write SQLite ----------------------------------------------------
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql" / "schema.sql").read_text())
    for name, df in [("dim_season", dim_season), ("dim_team", dim_team),
                     ("dim_player", dim_player), ("fact_player_season", fact)]:
        df.to_sql(name, con, if_exists="append", index=False)
    con.commit()
    con.close()

    # --- write CSVs for Power BI -----------------------------------------
    CSV_DIR.mkdir(parents=True, exist_ok=True)
    for name, df in [("dim_season", dim_season), ("dim_team", dim_team),
                     ("dim_player", dim_player), ("fact_player_season", fact)]:
        df.to_csv(CSV_DIR / f"{name}.csv", index=False)

    print(f"Built {DB.name}: {len(fact)} fact rows, {len(dim_player)} players, "
          f"{len(dim_team)} teams, {len(dim_season)} seasons")


if __name__ == "__main__":
    main()
