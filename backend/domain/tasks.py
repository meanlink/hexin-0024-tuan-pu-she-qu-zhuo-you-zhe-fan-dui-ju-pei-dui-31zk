from core.errors import DomainError
from domain.history import previous_pairs
from domain.ratings import estimate
from domain.registration import list_entrants
from domain.rounds import current
from domain.seasons import require
from domain.table_optimizer import best_tables


def run(conn, kind, payload):
    if kind != "pair-round":
        raise DomainError(400, "Unsupported scheduling job")
    code, number = payload["code"], payload["number"]
    require(conn, code, lock=True)
    round_row = current(conn, code, number, lock=True)
    if round_row["state"] != "pairing":
        raise DomainError(409, "This round is no longer waiting for pairing")
    entrants = [entry for entry in list_entrants(conn, code) if entry["active"]]
    history = previous_pairs(conn, code)
    ratings, loss = estimate([row["nickname"] for row in entrants], history)
    past = {(row["home"], row["away"]) for row in history}
    solution = best_tables(entrants, ratings, past)
    if solution is None:
        reason = "No full board assignment exists without a repeated opponent"
        conn.execute(
            "UPDATE rounds SET state='rejected', rejection=%s WHERE season_code=%s AND number=%s",
            (reason, code, number),
        )
        return {"season": code, "round": number, "state": "rejected", "reason": reason}

    cost, boards = solution
    for index, (home, away, gap) in enumerate(boards, 1):
        conn.execute(
            "INSERT INTO pairings(season_code,round_number,board,home,away,score_gap) VALUES (%s,%s,%s,%s,%s,%s)",
            (code, number, index, home, away, gap),
        )
    conn.execute("UPDATE rounds SET state='draft' WHERE season_code=%s AND number=%s", (code, number))
    return {"season": code, "round": number, "state": "draft", "boards": len(boards),
            "mean_log_loss": round(loss, 6), "pairing_cost": round(cost, 6)}
