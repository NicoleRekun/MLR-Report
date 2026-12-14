-- Star schema for the NBA player-season data (one row per player per season).
PRAGMA foreign_keys = ON;

CREATE TABLE dim_season (
    season_id    INTEGER PRIMARY KEY,
    season_label TEXT    NOT NULL UNIQUE,   -- e.g. '2017-18'
    start_year   INTEGER NOT NULL
);

CREATE TABLE dim_team (
    team_id    INTEGER PRIMARY KEY,
    team_code  TEXT NOT NULL UNIQUE,        -- e.g. 'TOR'
    conference TEXT NOT NULL CHECK (conference IN ('East', 'West'))
);

CREATE TABLE dim_player (
    player_id   TEXT PRIMARY KEY,           -- Basketball-Reference id
    player_name TEXT NOT NULL
);

CREATE TABLE fact_player_season (
    player_id          TEXT    NOT NULL REFERENCES dim_player(player_id),
    season_id          INTEGER NOT NULL REFERENCES dim_season(season_id),
    team_id            INTEGER NOT NULL REFERENCES dim_team(team_id),
    position           TEXT,
    role               TEXT,
    age                INTEGER,
    games              INTEGER NOT NULL CHECK (games BETWEEN 0 AND 82),
    games_started      INTEGER NOT NULL CHECK (games_started <= games),
    minutes_per_game   REAL,
    points_per_game    REAL    NOT NULL,
    assists_per_game   REAL,
    rebounds_per_game  REAL,
    fg_made_per_game   REAL,
    fg_att_per_game    REAL,
    fg_pct             REAL,
    three_pct          REAL,
    ft_pct             REAL,
    salary             REAL,                -- NULL when not reported
    fan_votes          INTEGER,
    ballot_conference  TEXT,
    all_star           INTEGER NOT NULL CHECK (all_star IN (0, 1)),
    PRIMARY KEY (player_id, season_id)
);
