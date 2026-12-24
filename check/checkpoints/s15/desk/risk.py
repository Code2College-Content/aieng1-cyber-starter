# desk/risk.py   S01
POINTS = {"Low": 1, "Medium": 2, "High": 3}


def risk_score(likelihood, impact):
    """Turn two ratings into one label."""
    score = POINTS[likelihood] * POINTS[impact]
    if score >= 6:
        return f"High ({score})"
    if score >= 3:
        return f"Medium ({score})"
    return f"Low ({score})"
