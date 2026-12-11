CREATE TABLE seasons (
    code text PRIMARY KEY,
    title text NOT NULL,
    board_limit smallint NOT NULL CHECK (board_limit BETWEEN 2 AND 6),
    state text NOT NULL DEFAULT 'open' CHECK (state IN ('open','running','closed'))
);
CREATE TABLE entrants (
    season_code text NOT NULL REFERENCES seasons(code),
    nickname text NOT NULL,
    preferred_game text NOT NULL,
    active boolean NOT NULL DEFAULT true,
    PRIMARY KEY (season_code, nickname)
);
