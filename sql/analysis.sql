-- NBA scoring analysis (SQLite). Run with: sqlite3 nba.db < sql/analysis.sql
-- Each query is labelled Q1..Q7 and its results are saved in sql/RESULTS.md.

-- Q1. Do All-Stars score more? Average PPG, minutes and FG% by All-Star status.
SELECT CASE all_star WHEN 1 THEN 'All-Star' ELSE 'Non All-Star' END AS group_name,
       COUNT(*)                          AS player_seasons,
       ROUND(AVG(points_per_game), 2)    AS avg_ppg,
       ROUND(AVG(minutes_per_game), 1)   AS avg_minutes,
       ROUND(AVG(fg_pct), 3)             AS avg_fg_pct
FROM fact_player_season
GROUP BY all_star
ORDER BY avg_ppg DESC;

-- Q2. Playing time vs scoring: PPG by minutes-per-game bucket (mirrors the MP effect in the regression).
SELECT CASE
           WHEN minutes_per_game < 10 THEN '1: <10 min'
           WHEN minutes_per_game < 20 THEN '2: 10-19 min'
           WHEN minutes_per_game < 30 THEN '3: 20-29 min'
           ELSE                            '4: 30+ min'
       END                               AS minutes_bucket,
       COUNT(*)                          AS player_seasons,
       ROUND(AVG(points_per_game), 2)    AS avg_ppg,
       ROUND(AVG(points_per_game / NULLIF(minutes_per_game, 0)) * 36, 2) AS avg_pts_per_36
FROM fact_player_season
GROUP BY minutes_bucket
ORDER BY minutes_bucket;

-- Q3. Top 5 scorers in each season (window function).
WITH ranked AS (
    SELECT s.season_label, p.player_name, t.team_code, f.points_per_game,
           RANK() OVER (PARTITION BY f.season_id ORDER BY f.points_per_game DESC) AS season_rank
    FROM fact_player_season f
    JOIN dim_player p ON p.player_id = f.player_id
    JOIN dim_season s ON s.season_id = f.season_id
    JOIN dim_team   t ON t.team_id   = f.team_id
)
SELECT season_label, season_rank, player_name, team_code, points_per_game
FROM ranked
WHERE season_rank <= 5
ORDER BY season_label, season_rank;

-- Q4. Biggest season-over-season PPG jumps (LAG), players with 40+ games both seasons.
WITH seq AS (
    SELECT f.player_id, s.season_label, f.points_per_game, f.games,
           LAG(f.points_per_game) OVER w AS prev_ppg,
           LAG(f.games)           OVER w AS prev_games,
           LAG(s.start_year)      OVER w AS prev_year,
           s.start_year
    FROM fact_player_season f
    JOIN dim_season s ON s.season_id = f.season_id
    WINDOW w AS (PARTITION BY f.player_id ORDER BY s.start_year)
)
SELECT p.player_name, seq.season_label,
       seq.prev_ppg, seq.points_per_game AS ppg,
       ROUND(seq.points_per_game - seq.prev_ppg, 1) AS ppg_change
FROM seq
JOIN dim_player p ON p.player_id = seq.player_id
WHERE seq.prev_year = seq.start_year - 1          -- consecutive seasons only
  AND seq.games >= 40 AND seq.prev_games >= 40
ORDER BY ppg_change DESC
LIMIT 10;

-- Q5. Best scoring value: points per $1M of salary (40+ games, salary reported).
SELECT p.player_name, s.season_label, f.points_per_game,
       ROUND(f.salary / 1e6, 2)                                       AS salary_millions,
       ROUND(f.points_per_game * f.games / (f.salary / 1e6), 1)       AS season_points_per_million
FROM fact_player_season f
JOIN dim_player p ON p.player_id = f.player_id
JOIN dim_season s ON s.season_id = f.season_id
WHERE f.salary IS NOT NULL AND f.games >= 40 AND f.points_per_game >= 15
ORDER BY season_points_per_million DESC
LIMIT 10;

-- Q6. Scoring concentration: share of each team's points (among players in this dataset)
--     that came from its top scorer.
WITH team_pts AS (
    SELECT season_id, team_id, player_id,
           points_per_game * games AS season_points,
           ROW_NUMBER() OVER (PARTITION BY season_id, team_id
                              ORDER BY points_per_game * games DESC) AS rn
    FROM fact_player_season
),
team_totals AS (
    SELECT season_id, team_id, SUM(season_points) AS team_points
    FROM team_pts
    GROUP BY season_id, team_id
)
SELECT s.season_label, t.team_code, p.player_name AS top_scorer,
       ROUND(100.0 * tp.season_points / tt.team_points, 1) AS top_scorer_share_pct
FROM team_pts tp
JOIN team_totals tt ON tt.season_id = tp.season_id AND tt.team_id = tp.team_id
JOIN dim_season  s  ON s.season_id  = tp.season_id
JOIN dim_team    t  ON t.team_id    = tp.team_id
JOIN dim_player  p  ON p.player_id  = tp.player_id
WHERE tp.rn = 1
ORDER BY top_scorer_share_pct DESC
LIMIT 10;

-- Q7. Scoring by position and conference (team conference from dim_team).
SELECT t.conference, f.position,
       COUNT(*)                       AS player_seasons,
       ROUND(AVG(f.points_per_game), 2) AS avg_ppg,
       SUM(f.all_star)                AS all_star_selections
FROM fact_player_season f
JOIN dim_team t ON t.team_id = f.team_id
GROUP BY t.conference, f.position
ORDER BY t.conference, avg_ppg DESC;
