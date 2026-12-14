# MLR-Report
**Focus Question:** To what extent do key performance criteria and playing time metrics influence an NBA player’s points per game?

**Software Tools:** 
- R (libraries: car)
- PowerBI
- Excel
- Word

**Methods:**
- Normality, Constant Variance, Linearity, Uncorrelated Errors assumptions check
- Plotting (QQ plot, historgram, residual vs. fitted...)
- Transformations and Model Refinement
- ANOVA & Multicollinearity
- Problematic Observations & Automated Selection Methods

**Purpose:**
This analysis explores the impact of key performance metrics—minutes played (MP), games started (GS), games played (G), field goal percentage (FG%), assists (AST), and All-Star appearances (Play)—on an NBA player's scoring performance, Points Per Game (PPG). Focusing on data from the 2015–2023 seasons, it highlights how these variables shape scoring trends within the context of modern basketball.

---

## SQL and Power BI extension

The regression data is also modelled as a SQLite star schema with SQL analysis, automated accuracy checks, and a Power BI model with DAX measures.

**Data:** 1,408 player-seasons, 660 players, 30 teams, seasons 2016-17 to 2018-19.

| Path | What it is |
|---|---|
| `sql/schema.sql` | Star schema: `fact_player_season` with `dim_player`, `dim_season`, `dim_team` (keys, foreign keys, CHECK constraints) |
| `scripts/build_database.py` | Loads the Excel file, cleans it, builds `nba.db` and the Power BI CSVs |
| `sql/analysis.sql` | 7 queries: joins, CTEs, `CASE` buckets, window functions (`RANK`, `ROW_NUMBER`, `LAG`) |
| `sql/RESULTS.md` | Output of every query |
| `scripts/validate.py` | 16 accuracy checks that recompute numbers from the raw Excel with pandas and compare them with SQL |
| `powerbi/measures.dax` | DAX measures (`CALCULATE`, `SUMX`, `DIVIDE`, `RANKX`, `REMOVEFILTERS`) |
| `powerbi/README.md` | How to build the report, plus expected values for checking each measure |

**Run it:**

```bash
pip install -r requirements.txt
python scripts/build_database.py   # builds nba.db and powerbi/data/*.csv
python scripts/run_analysis.py     # writes sql/RESULTS.md
python scripts/validate.py         # 16/16 checks should pass
```

**Some findings:** All-Stars averaged 23.0 PPG against 8.0 for everyone else. Scoring rises with minutes (2.1 PPG under 10 minutes, 18.2 PPG at 30+), and so does efficiency (12.1 vs 19.7 points per 36 minutes), which matches the positive minutes coefficient in the regression.

**Data quality notes:**
- The raw `Conference` column is the player's All-Star ballot conference, which does not match the final team for traded players, and East was spelled `Est`. The model keeps it as `ballot_conference` (spelling fixed) and takes team conference from the official 2016-2019 alignment in `dim_team`.
- 62 rows have no salary. They stay NULL, not 0, and salary-based metrics exclude them from both sides of the ratio.
