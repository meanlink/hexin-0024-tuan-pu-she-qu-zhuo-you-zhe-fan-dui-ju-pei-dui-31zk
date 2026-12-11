from functools import lru_cache


def best_tables(entrants, ratings, past):
    """Minimize total skill gap, using a small preference penalty for unlike games."""
    players = {row["nickname"]: row["preferred_game"] for row in entrants}
    names = tuple(sorted(players))

    @lru_cache(maxsize=None)
    def solve(remaining):
        if not remaining:
            return 0.0, ()
        home, *available = remaining
        candidates = []
        for away in available:
            if (home, away) in past:
                continue
            next_round = solve(tuple(name for name in available if name != away))
            if next_round is None:
                continue
            gap = abs(ratings[home] - ratings[away])
            penalty = 0.15 if players[home] != players[away] else 0
            candidates.append((gap + penalty + next_round[0], ((home, away, gap), *next_round[1])))
        return min(candidates) if candidates else None

    return solve(names)
