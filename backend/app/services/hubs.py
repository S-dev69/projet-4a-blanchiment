"""Détection des hubs (comptes très connectés)."""


def classify_pattern(in_degree: int, out_degree: int) -> str:
    """collector : reçoit de beaucoup de comptes ; distributor : envoie à beaucoup ; relay : les deux."""
    total = in_degree + out_degree
    ratio_in = in_degree / total if total else 0.5
    if ratio_in >= 0.75:
        return "collector"
    if ratio_in <= 0.25:
        return "distributor"
    return "relay"


def get_hubs(ctx, limit: int, min_degree: int, include_blocked: bool) -> list[dict]:
    rows = ctx.repo.top_degree(limit=limit, min_degree=min_degree, include_blocked=include_blocked)
    risk = ctx.risk()
    for r in rows:
        r["pattern"] = classify_pattern(r["in_degree"], r["out_degree"])
        rs = risk.get(r["account_id"])
        r["risk_score"] = rs.score if rs else None
    return rows
