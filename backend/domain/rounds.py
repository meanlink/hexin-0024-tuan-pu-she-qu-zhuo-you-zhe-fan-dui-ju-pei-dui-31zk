from core.errors import DomainError
from core.jobs import enqueue
from domain import opening
from domain.seasons import require


def current(conn, code, number, *, lock=False):
    query = "SELECT * FROM rounds WHERE season_code=%s AND number=%s" + (" FOR UPDATE" if lock else "")
    round_row = conn.execute(query, (code, number)).fetchone()
    if round_row is None:
        raise DomainError(404, "Round was not found")
    return round_row


def schedule(conn, code):
    season = require(conn, code, lock=True)
    if season["state"] == "closed":
        raise DomainError(409, "Season has already closed")
    if conn.execute("SELECT 1 FROM rounds WHERE season_code=%s AND state<>'closed'", (code,)).fetchone():
        raise DomainError(409, "A round is already awaiting disposition")
    number = conn.execute(
        "SELECT coalesce(max(number),0)+1 AS number FROM rounds WHERE season_code=%s", (code,)
    ).fetchone()["number"]
    if number > 15:
        raise DomainError(409, "Round capacity is exhausted")
    total = conn.execute(
        "SELECT count(*) AS total FROM entrants WHERE season_code=%s AND active", (code,)
    ).fetchone()["total"]
    if total < 4 or total % 2 or total > 2 * season["board_limit"]:
        raise DomainError(409, "Pairing requires an even roster of at least four with enough boards")

    job = enqueue(conn, "pair-round", {"code": code, "number": number})
    round_row = conn.execute(
        "INSERT INTO rounds(season_code,number,state,job_id) VALUES (%s,%s,'pairing',%s) RETURNING *",
        (code, number, job["id"]),
    ).fetchone()
    conn.execute("UPDATE seasons SET state='running' WHERE code=%s", (code,))
    return round_row


def lock_tables(conn, code, number):
    require(conn, code, lock=True)
    row = current(conn, code, number, lock=True)
    if row["state"] == "locked":
        # 幂等重放：两名值班员并发锁桌、或一人中断后重试时，第二次及以后的
        # 锁定直接返回第一次锁定的桌单，先手绝不重新生成。
        return row
    if row["state"] != "draft":
        raise DomainError(409, "Only a completed draft can be locked")

    boards = conn.execute(
        "SELECT board,home,away FROM pairings "
        "WHERE season_code=%s AND round_number=%s ORDER BY board FOR UPDATE",
        (code, number),
    ).fetchall()
    if not boards:
        raise DomainError(409, "This round has no board assignments to lock")

    first_players = opening.assign_openings(conn, code, number, boards)
    for board in boards:
        first_player = first_players[board["board"]]
        if first_player not in (board["home"], board["away"]):
            raise DomainError(500, "Opening assignment is not seated on the board")
        conn.execute(
            "UPDATE pairings SET first_player=%s "
            "WHERE season_code=%s AND round_number=%s AND board=%s",
            (first_player, code, number, board["board"]),
        )
    return conn.execute(
        "UPDATE rounds SET state='locked' WHERE season_code=%s AND number=%s RETURNING *", (code, number)
    ).fetchone()


def discard(conn, code, number):
    require(conn, code, lock=True)
    row = current(conn, code, number, lock=True)
    if row["state"] != "rejected":
        raise DomainError(409, "Only a rejected schedule may be discarded")
    conn.execute("DELETE FROM rounds WHERE season_code=%s AND number=%s", (code, number))
    return {"season_code": code, "discarded_round": number}


def finish(conn, code, number):
    require(conn, code, lock=True)
    row = current(conn, code, number, lock=True)
    if row["state"] != "locked":
        raise DomainError(409, "Lock the board assignments before closing a round")
    outstanding = conn.execute(
        "SELECT 1 FROM pairings p LEFT JOIN receipts r USING(season_code,round_number,board) "
        "WHERE p.season_code=%s AND p.round_number=%s AND r.winner IS NULL", (code, number)
    ).fetchone()
    if outstanding:
        raise DomainError(409, "Every occupied board must submit a result")
    return conn.execute(
        "UPDATE rounds SET state='closed' WHERE season_code=%s AND number=%s RETURNING *", (code, number)
    ).fetchone()
