from core.errors import DomainError
from domain.seasons import require


def list_entrants(conn, code):
    require(conn, code)
    return conn.execute(
        "SELECT nickname,preferred_game,active,reg_seq FROM entrants "
        "WHERE season_code=%s ORDER BY nickname", (code,)
    ).fetchall()


def register(conn, code, entry):
    season = require(conn, code, lock=True)
    if season["state"] != "open":
        raise DomainError(409, "Registration ends when the first round is requested")
    count = conn.execute(
        "SELECT count(*) AS total FROM entrants WHERE season_code=%s AND active", (code,)
    ).fetchone()["total"]
    if count >= 2 * season["board_limit"]:
        raise DomainError(409, "Physical tables are full")
    # 赛季行锁已把同一赛季的报名串行化；序号即值班员看到的报名次序。
    reg_seq = conn.execute(
        "SELECT coalesce(max(reg_seq), 0) + 1 AS seq FROM entrants WHERE season_code=%s",
        (code,),
    ).fetchone()["seq"]
    return conn.execute(
        "INSERT INTO entrants(season_code,nickname,preferred_game,reg_seq) "
        "VALUES (%s,%s,%s,%s) RETURNING *",
        (code, entry.nickname, entry.preferred_game, reg_seq),
    ).fetchone()


def withdraw(conn, code, nickname):
    season = require(conn, code, lock=True)
    if season["state"] == "closed":
        raise DomainError(409, "A closed season cannot be changed")
    blocked = conn.execute(
        "SELECT 1 FROM rounds WHERE season_code=%s AND state IN ('pairing','draft','locked')", (code,)
    ).fetchone()
    if blocked:
        raise DomainError(409, "Withdrawal is blocked while a table assignment is active")
    row = conn.execute(
        "UPDATE entrants SET active=false WHERE season_code=%s AND nickname=%s AND active RETURNING *",
        (code, nickname),
    ).fetchone()
    if row is None:
        raise DomainError(404, "Active entrant not found")
    return row
