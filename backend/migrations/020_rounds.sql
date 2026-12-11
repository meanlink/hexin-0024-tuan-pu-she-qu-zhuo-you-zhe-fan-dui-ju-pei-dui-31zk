CREATE TABLE rounds (
    season_code text NOT NULL REFERENCES seasons(code),
    number smallint NOT NULL CHECK (number BETWEEN 1 AND 15),
    state text NOT NULL CHECK (state IN ('pairing','draft','rejected','locked','closed')),
    rejection text,
    job_id bigint REFERENCES jobs(id),
    PRIMARY KEY (season_code, number),
    CHECK ((state = 'rejected') = (rejection IS NOT NULL))
);
CREATE UNIQUE INDEX rounds_one_open ON rounds (season_code) WHERE state IN ('pairing','draft','locked','rejected');
