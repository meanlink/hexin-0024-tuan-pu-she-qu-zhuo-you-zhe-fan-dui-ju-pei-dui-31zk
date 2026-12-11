from math import exp, log1p


def estimate(names, results, *, penalty=0.25):
    """Fit regularized Bradley–Terry log strengths by batch gradient descent."""
    roster = {name: 0.0 for name in names}
    for row in results:
        roster.setdefault(row["home"], 0.0)
        roster.setdefault(row["away"], 0.0)
    if not results:
        return roster, 0.0

    participation = {name: 0 for name in roster}
    for row in results:
        participation[row["home"]] += 1
        participation[row["away"]] += 1
    step = 1 / (penalty + max(participation.values()) / 2)
    for _ in range(250):
        gradient = {name: penalty * strength for name, strength in roster.items()}
        for row in results:
            home, away = row["home"], row["away"]
            difference = roster[home] - roster[away]
            residual = 1 / (1 + exp(-difference)) - float(row["winner"] == home)
            gradient[home] += residual
            gradient[away] -= residual
        if max(map(abs, gradient.values())) < 1e-8:
            break
        for name in roster:
            roster[name] -= step * gradient[name]

    loss = sum(
        log1p(exp(roster[row["away"]] - roster[row["home"]]))
        if row["winner"] == row["home"]
        else log1p(exp(roster[row["home"]] - roster[row["away"]]))
        for row in results
    )
    return roster, loss / len(results)
