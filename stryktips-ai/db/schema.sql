-- Datamodell för Stryktips-AI (SQLite/PostgreSQL-kompatibel i stort).
-- Princip: allt med tidsstämpel och källa, så att läget vid spelstopp kan återskapas.

CREATE TABLE draw (
    id              INTEGER PRIMARY KEY,
    game            TEXT NOT NULL DEFAULT 'stryktipset',  -- även europatipset/topptipset
    draw_number     INTEGER NOT NULL,                       -- Svenska Spels omgångsnummer
    close_time      TIMESTAMP NOT NULL,                     -- spelstopp
    turnover_sek    NUMERIC,                                -- omsättning vid spelstopp
    jackpot_sek     NUMERIC,
    correct_row     TEXT,                                   -- t.ex. '1X21...', när klar
    UNIQUE (game, draw_number)
);

CREATE TABLE draw_event (
    id              INTEGER PRIMARY KEY,
    draw_id         INTEGER NOT NULL REFERENCES draw(id),
    event_nr        INTEGER NOT NULL CHECK (event_nr BETWEEN 1 AND 13),
    home_team       TEXT NOT NULL,
    away_team       TEXT NOT NULL,
    league          TEXT,
    kickoff         TIMESTAMP,
    result_sign     TEXT CHECK (result_sign IN ('1', 'X', '2')),
    home_goals      INTEGER,
    away_goals      INTEGER,
    UNIQUE (draw_id, event_nr)
);

-- Folkets streck vid en tidpunkt. Spara flera ögonblicksbilder per omgång.
CREATE TABLE streck_snapshot (
    id              INTEGER PRIMARY KEY,
    draw_event_id   INTEGER NOT NULL REFERENCES draw_event(id),
    captured_at     TIMESTAMP NOT NULL,
    pct_1           NUMERIC NOT NULL,
    pct_x           NUMERIC NOT NULL,
    pct_2           NUMERIC NOT NULL,
    source          TEXT NOT NULL DEFAULT 'svenskaspel'
);

CREATE TABLE odds_snapshot (
    id              INTEGER PRIMARY KEY,
    draw_event_id   INTEGER NOT NULL REFERENCES draw_event(id),
    bookmaker       TEXT NOT NULL,                          -- pinnacle, betfair_ex, unibet ...
    captured_at     TIMESTAMP NOT NULL,
    odds_1          NUMERIC NOT NULL,
    odds_x          NUMERIC NOT NULL,
    odds_2          NUMERIC NOT NULL,
    is_closing      BOOLEAN NOT NULL DEFAULT FALSE,
    source          TEXT NOT NULL                           -- vilken tjänst/API
);

CREATE TABLE team_news (
    id              INTEGER PRIMARY KEY,
    draw_event_id   INTEGER REFERENCES draw_event(id),
    team            TEXT NOT NULL,
    captured_at     TIMESTAMP NOT NULL,
    kind            TEXT NOT NULL,                          -- injury, suspension, lineup, rotation, other
    player          TEXT,
    detail          TEXT,
    source_url      TEXT
);

-- Sannolikheter som analysen faktiskt använde.
CREATE TABLE prediction (
    id              INTEGER PRIMARY KEY,
    draw_event_id   INTEGER NOT NULL REFERENCES draw_event(id),
    model_version   TEXT NOT NULL,                          -- t.ex. 'power-consensus-v1'
    created_at      TIMESTAMP NOT NULL,
    p_1             NUMERIC NOT NULL,
    p_x             NUMERIC NOT NULL,
    p_2             NUMERIC NOT NULL,
    note            TEXT                                    -- motivering, t.ex. från AI-lagret
);

CREATE TABLE bet_system (
    id              INTEGER PRIMARY KEY,
    draw_id         INTEGER NOT NULL REFERENCES draw(id),
    created_at      TIMESTAMP NOT NULL,
    picks           TEXT NOT NULL,                          -- t.ex. '1,1X,2,1X2,...' (13 fält)
    reduction       TEXT,                                   -- NULL = fullt system
    rows            INTEGER NOT NULL,
    cost_sek        NUMERIC NOT NULL,
    params          TEXT,                                   -- JSON: värdevikt, min_värde, metod
    played          BOOLEAN NOT NULL DEFAULT FALSE,
    best_correct    INTEGER,                                -- antal rätt efteråt
    winnings_sek    NUMERIC
);

CREATE TABLE payout (
    draw_id         INTEGER NOT NULL REFERENCES draw(id),
    correct         INTEGER NOT NULL CHECK (correct BETWEEN 10 AND 13),
    winners         INTEGER,
    amount_sek      NUMERIC,
    PRIMARY KEY (draw_id, correct)
);

CREATE INDEX idx_streck_event ON streck_snapshot (draw_event_id, captured_at);
CREATE INDEX idx_odds_event ON odds_snapshot (draw_event_id, bookmaker, captured_at);
