CREATE TABLE pairings (
    season_code text NOT NULL,
    round_number smallint NOT NULL,
    board smallint NOT NULL CHECK (board BETWEEN 1 AND 6),
    home text NOT NULL,
    away text NOT NULL,
    score_gap double precision NOT NULL CHECK (score_gap >= 0),
    PRIMARY KEY (season_code, round_number, board),
    FOREIGN KEY (season_code, round_number) REFERENCES rounds(season_code, number),
    FOREIGN KEY (season_code, home) REFERENCES entrants(season_code, nickname),
    FOREIGN KEY (season_code, away) REFERENCES entrants(season_code, nickname),
    CHECK (home COLLATE "C" < away COLLATE "C"),
    UNIQUE (season_code, round_number, home, away)
);
CREATE INDEX pairings_history ON pairings(season_code, home, away);
