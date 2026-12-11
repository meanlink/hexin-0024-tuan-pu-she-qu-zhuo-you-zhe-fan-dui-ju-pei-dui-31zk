CREATE TABLE receipts (
    season_code text NOT NULL,
    round_number smallint NOT NULL,
    board smallint NOT NULL,
    winner text NOT NULL,
    recorded_by bigint NOT NULL REFERENCES users(id),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (season_code, round_number, board),
    FOREIGN KEY (season_code, round_number, board) REFERENCES pairings(season_code, round_number, board),
    FOREIGN KEY (season_code, winner) REFERENCES entrants(season_code, nickname)
);
