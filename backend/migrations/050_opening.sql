-- 开局先手（first mover）与报名次序。
-- pairings.home/away 仍按昵称 C 序规范化存储（配对与历史去重的基准），
-- 每桌真正的开局者单独记在 first_player，由锁桌事务按规则一次性写入。

ALTER TABLE entrants ADD COLUMN reg_seq integer;

-- 为既有名单补一个稳定的报名序号（演示赛季等历史数据）。
WITH ordered AS (
    SELECT season_code, nickname,
           row_number() OVER (PARTITION BY season_code ORDER BY nickname COLLATE "C") AS seq
    FROM entrants
)
UPDATE entrants e SET reg_seq = o.seq
FROM ordered o
WHERE e.season_code = o.season_code AND e.nickname = o.nickname AND e.reg_seq IS NULL;

CREATE UNIQUE INDEX entrants_season_reg_seq_key
    ON entrants (season_code, reg_seq) WHERE reg_seq IS NOT NULL;

ALTER TABLE pairings ADD COLUMN first_player text;

ALTER TABLE pairings ADD CONSTRAINT pairings_first_player_seat_chk
    CHECK (first_player IS NULL OR first_player = home OR first_player = away);

ALTER TABLE pairings ADD CONSTRAINT pairings_first_player_entrant_fkey
    FOREIGN KEY (season_code, first_player)
    REFERENCES entrants (season_code, nickname);

CREATE INDEX pairings_first_player_lookup
    ON pairings (season_code, first_player);
