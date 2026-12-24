# desk/risk.py   S01
POINTS = {"Low": 1, "Medium": 2, "High": 3}


def risk_score(likelihood, impact):
    """Turn two ratings into one label."""
    score = POINTS[likelihood] * POINTS[impact]
    if score >= 6:
        return "High"
    if score >= 3:
        return "Medium"
    return "Low"
# Known answer case: Medium likelihood, High impact.
