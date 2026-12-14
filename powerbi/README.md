# Power BI dashboard: NBA scoring drivers

This folder turns the STA302 regression data into a Power BI report with a star-schema model and DAX measures. The CSVs in `data/` are produced by `scripts/build_database.py`, so they always match `nba.db`.

## 1. Load the data

1. Open Power BI Desktop, then choose **Get data > Text/CSV** and load the four files in `powerbi/data/`.
2. In Power Query, check the column types: `salary` as Decimal Number, `fg_pct` / `three_pct` / `ft_pct` as Decimal Number, `all_star` as Whole Number. Close & Apply.

## 2. Build the star schema (Model view)

| From (many) | To (one) | Key |
|---|---|---|
| fact_player_season | dim_player | player_id |
| fact_player_season | dim_season | season_id |
| fact_player_season | dim_team | team_id |

All relationships are one-to-many, single direction, from dimension to fact. Sort `dim_season[season_label]` by `start_year`, and hide the ID columns in the fact table so report users only see the dimension fields.

## 3. Add the measures

Paste each block from [`measures.dax`](measures.dax) as a new measure on `fact_player_season`. Highlights:

- **Total Points** uses `SUMX` because the source is per-game averages, so it rebuilds season totals row by row.
- **All-Star PPG** and **All-Star Share %** use `CALCULATE` to change filter context.
- **PPG YoY %** finds the previous season with `REMOVEFILTERS` on the season dimension (there is no date column, so `SAMEPERIODLASTYEAR` does not apply).
- **Points per $1M Salary** filters out blank salaries in the numerator and denominator.
- **Player PPG Rank** uses `RANKX` over `ALLSELECTED` so the rank follows the slicers.

## 4. Suggested report page

- Cards: Players, Avg PPG, All-Star PPG, Starter Rate %
- Clustered column: Avg PPG by `dim_season[season_label]`, with PPG YoY % as a tooltip
- Scatter: `minutes_per_game` (x) vs `points_per_game` (y), legend `all_star`. This shows the minutes effect from the regression.
- Table: player_name, Avg PPG, Player PPG Rank, Points per $1M Salary
- Slicers: season, conference, position

## 5. Verify the measures

Every measure was checked against an independent SQL query on `nba.db` (see `scripts/validate.py` and `sql/analysis.sql`). With no slicers applied, the cards should show:

| Measure | Expected value | SQL used to check |
|---|---|---|
| Player Seasons | 1,408 | `SELECT COUNT(*) FROM fact_player_season` |
| Players | 660 | `SELECT COUNT(DISTINCT player_id) ...` |
| Avg PPG | 8.79 | `SELECT AVG(points_per_game) ...` |
| Total Points | 780,284 (780,283.5) | `SELECT SUM(points_per_game * games) ...` |
| Weighted PPG | 10.24 | `SUM(points_per_game * games) / SUM(games)` |
| All-Star PPG | 23.01 | Q1 in `sql/RESULTS.md` |
| Non All-Star PPG | 8.02 | Q1 in `sql/RESULTS.md` |
| All-Star Share % | 5.18% | 73 / 1,408 |
| Starter Rate % | 47.9% | `SUM(games_started) / SUM(games)` |
| Points per $1M Salary | 81.9 | same ratio `WHERE salary IS NOT NULL` |

By season (Avg PPG and PPG YoY %):

| Season | Avg PPG | PPG YoY % |
|---|---|---|
| 2016-17 | 8.90 | blank (no prior season) |
| 2017-18 | 8.42 | -5.40% |
| 2018-19 | 9.08 | +7.83% |

Spot check: filter to James Harden and Avg PPG should read 29.1, 30.4 and 36.1 across the three seasons.

If a card does not match, the usual causes are a relationship pointing the wrong way, `salary` loaded as text, or a slicer still applied.
