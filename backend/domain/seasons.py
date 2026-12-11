from core.errors import DomainError


def overview(conn):
    return conn.execute(
        "SELECT s.*, count(e.nickname) FILTER (WHERE e.active) AS active_entrants "
        "FROM seasons s LEFT JOIN entrants e ON e.season_code=s.code "
        "GROUP BY s.code ORDER BY s.code"
    ).fetchall()


def require(conn, code, *, lock=False):
    statement = "SELECT * FROM seasons WHERE code=%s" + (" FOR UPDATE" if lock else "")
    row = conn.execute(statement, (code,)).fetchone()
    if row is None:
        raise DomainError(404, "Season was not found")
    return row


def open_season(conn, entry):
    return conn.execute(
        "INSERT INTO seasons(code,title,board_limit) VALUES (%s,%s,%s) RETURNING *",
        (entry.code, entry.title, entry.board_limit),
    ).fetchone()


def close_season(conn, code):
    season = require(conn, code, lock=True)
    if season["state"] != "running":
        raise DomainError(409, "Season is not running")
    if conn.execute("SELECT 1 FROM rounds WHERE season_code=%s AND state<>'closed'", (code,)).fetchone():
        raise DomainError(409, "Finish or discard the current round first")
    return conn.execute(
        "UPDATE seasons SET state='closed' WHERE code=%s RETURNING *", (code,)
    ).fetchone()
