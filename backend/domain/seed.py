def seed(conn):
    conn.execute(
        "INSERT INTO seasons(code,title,board_limit) VALUES ('DONG-01','冬日新手折返赛',2) ON CONFLICT DO NOTHING"
    )
    for name, game in (("阿文", "tiles"), ("北桥", "tiles"), ("晨海", "deduction"), ("朵云", "deduction")):
        conn.execute(
            "INSERT INTO entrants(season_code,nickname,preferred_game) VALUES ('DONG-01',%s,%s) "
            "ON CONFLICT DO NOTHING", (name, game),
        )
