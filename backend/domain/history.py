def previous_pairs(conn, code):
    return conn.execute(
        "SELECT p.home,p.away,r.winner FROM pairings p "
        "JOIN rounds t ON (t.season_code,t.number)=(p.season_code,p.round_number) "
        "JOIN receipts r ON (r.season_code,r.round_number,r.board)=(p.season_code,p.round_number,p.board) "
        "WHERE p.season_code=%s AND t.state='closed' ORDER BY t.number,p.board",
        (code,),
    ).fetchall()
