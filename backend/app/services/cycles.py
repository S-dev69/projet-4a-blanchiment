"""Détection de circuits (A -> B -> C -> A) : schéma classique de blanchiment."""
from typing import Iterator

import networkx as nx


def _rotate(cycle: list[str]) -> list[str]:
    """Normalise le circuit pour qu'il commence par le plus petit identifiant."""
    i = cycle.index(min(cycle))
    return cycle[i:] + cycle[:i]


def _cycle_stats(G: nx.DiGraph, cycle: list[str]) -> dict:
    cyc = _rotate(list(cycle))
    k = len(cyc)
    edges = [G[cyc[i]][cyc[(i + 1) % k]] for i in range(k)]
    totals = [e["total"] for e in edges]
    biggest = max(totals)
    return {
        "accounts": cyc,
        "length": k,
        "total_amount": round(sum(totals), 2),
        "bottleneck_amount": round(min(totals), 2),
        # min/max des montants le long du circuit : proche de 1 => l'argent « tourne » à l'identique
        "uniformity": round(min(totals) / biggest, 4) if biggest > 0 else 0.0,
        "tx_count": sum(e["count"] for e in edges),
        "has_fraud_label": any(G.nodes[a].get("fraud") for a in cyc),
    }


def iter_cycle_stats(
    G: nx.DiGraph,
    min_len: int = 3,
    max_len: int = 6,
    min_amount: float = 0.0,
    min_uniformity: float = 0.0,
    scan_cap: int = 50_000,
    state: dict | None = None,
) -> Iterator[dict]:
    """Parcourt les circuits simples de longueur [min_len, max_len].

    scan_cap borne le nombre de circuits examinés (le nombre de circuits explose vite
    sur un grand graphe dense). Si `state` est fourni, state["capped"] indique si la borne
    a été atteinte.
    """
    if state is not None:
        state["capped"] = False
    H = G
    if min_amount > 0:
        H = G.edge_subgraph([(u, v) for u, v, d in G.edges(data=True) if d["total"] >= min_amount])
    scanned = 0
    for scc in nx.strongly_connected_components(H):
        if len(scc) < max(min_len, 2):
            continue
        sub = H.subgraph(scc)
        for cyc in nx.simple_cycles(sub, length_bound=max_len):
            if len(cyc) < min_len:
                continue
            scanned += 1
            if scanned > scan_cap:
                if state is not None:
                    state["capped"] = True
                return
            stats = _cycle_stats(G, cyc)
            if stats["uniformity"] >= min_uniformity:
                yield stats


def find_cycles(
    G: nx.DiGraph,
    min_len: int = 3,
    max_len: int = 6,
    min_amount: float = 0.0,
    min_uniformity: float = 0.0,
    max_results: int = 50,
    scan_cap: int = 50_000,
) -> tuple[list[dict], bool]:
    """Renvoie (circuits triés par montant du maillon le plus faible décroissant, borne_atteinte)."""
    state: dict = {}
    found = list(iter_cycle_stats(G, min_len, max_len, min_amount, min_uniformity, scan_cap, state))
    found.sort(key=lambda c: (-c["bottleneck_amount"], c["accounts"]))
    return found[:max_results], state.get("capped", False)


def count_cycles(G: nx.DiGraph, max_len: int = 6, cap: int = 5000) -> tuple[int, bool]:
    state: dict = {}
    n = sum(1 for _ in iter_cycle_stats(G, 3, max_len, scan_cap=cap, state=state))
    return n, state.get("capped", False)
