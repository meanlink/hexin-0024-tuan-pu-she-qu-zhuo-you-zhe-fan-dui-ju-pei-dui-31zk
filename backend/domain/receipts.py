from core.errors import DomainError
from domain.rounds import current
from domain.seasons import require


def record(conn, code, number, board, winner, user_id):
    require(conn, code, lock=True)
    stage = current(conn, code, number, lock=True)
    if stage["state"] != "locked":
        raise DomainError(409, "Results may only be registered against a locked assignment")
    table = conn.execute(
        "SELECT home,away FROM pairings WHERE season_code=%s AND round_number=%s AND board=%s",
        (code, number, board),
    ).fetchone()
    if table is None:
        raise DomainError(404, "Board was not found")
    if winner not in (table["home"], table["away"]):
        raise DomainError(409, "Winner is not seated on this board")
    return conn.execute(
        "INSERT INTO receipts(season_code,round_number,board,winner,recorded_by) "
        "VALUES (%s,%s,%s,%s,%s) RETURNING *", (code, number, board, winner, user_id),
    ).fetchone()
