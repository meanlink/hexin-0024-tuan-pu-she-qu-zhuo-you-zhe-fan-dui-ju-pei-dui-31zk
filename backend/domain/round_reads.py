from domain.history import previous_pairs
from domain.ratings import estimate
from domain.registration import list_entrants
from domain.rounds import current


def detail(conn, code, number):
    row = current(conn, code, number)
    boards = conn.execute(
        "SELECT p.board,p.home,p.away,p.first_player,p.first_player AS first,"
        "p.score_gap,r.winner,r.recorded_at "
        "FROM pairings p LEFT JOIN receipts r USING(season_code,round_number,board) "
        "WHERE p.season_code=%s AND p.round_number=%s ORDER BY p.board",
        (code, number),
    ).fetchall()
    return {**row, "boards": boards}


def leaderboard(conn, code):
    entrants = list_entrants(conn, code)
    names = [row["nickname"] for row in entrants if row["active"]]
    results = previous_pairs(conn, code)
    ratings, loss = estimate(names, results)
    ranking = [{"nickname": name, "strength": round(ratings[name], 6),
                "wins": sum(row["winner"] == name for row in results)} for name in names]
    ranking.sort(key=lambda row: (-row["strength"], row["nickname"]))
    return {"season": code, "results_used": len(results), "mean_log_loss": round(loss, 6), "ranking": ranking}
