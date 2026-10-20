"""Sous-graphe prêt à afficher côté frontend (nœuds + arêtes + score de risque)."""
from app.services.graph_utils import undirected_bfs


def build_graph_view(ctx, center: str | None, radius: int, limit: int) -> dict:
    A = ctx.active_graph()
    risk = ctx.risk()
    feats = ctx.features()

    def score(n: str) -> float:
        r = risk.get(n)
        return r.score if r else 0.0

    if center is not None:
        if center not in A:
            raise KeyError(center)
        dist = undirected_bfs(A, center, radius)
        ordered = sorted(dist, key=lambda n: (dist[n], -A.degree(n), n))
    else:  # sans centre : les comptes les plus à risque
        ordered = sorted(A.nodes, key=lambda n: (-score(n), -A.degree(n), n))
    keep = set(ordered[:limit])
    sub = A.subgraph(keep)
    nodes = []
    for n, d in sub.nodes(data=True):
        r = risk.get(n)
        nodes.append(
            {
                "id": n,
                "degree": A.degree(n),
                "risk_score": r.score if r else None,
                "risk_level": r.level if r else None,
                "known_fraud": bool(d.get("fraud")),
                "blocked": bool(d.get("blocked")),
                "in_cycle": bool(feats[n].suspicious_cycle_count) if n in feats else False,
            }
        )
    edges = [
        {"source": u, "target": v, "tx_count": d["count"], "total_amount": round(d["total"], 2), "fraud": bool(d["fraud"])}
        for u, v, d in sub.edges(data=True)
    ]
    return {"nodes": nodes, "edges": edges, "truncated": len(ordered) > limit}
