"""Simulation : « si on bloque ce(s) compte(s), le réseau de fraude s'effondre-t-il ? »

Le réseau étudié (`scope`) est :
- component : la composante connexe (sens des arêtes ignoré) qui contient les comptes bloqués ;
- ego       : les comptes à au plus `radius` sauts des comptes bloqués ;
- fraud     : le sous-graphe des comptes liés à une fraude connue (label du jeu de données).
On compare les métriques du réseau avant / après retrait des comptes.
"""
import networkx as nx

from app.services.cycles import count_cycles
from app.services.graph_utils import undirected_bfs


def select_network(A: nx.DiGraph, targets: set[str], scope: str, radius: int) -> nx.DiGraph:
    if scope == "fraud":
        nodes = {n for n, d in A.nodes(data=True) if d.get("fraud")}
    elif scope == "ego":
        nodes = set()
        for t in targets:
            nodes |= set(undirected_bfs(A, t, cutoff=radius))
    else:  # component
        nodes = set()
        for t in targets:
            nodes |= set(undirected_bfs(A, t))
    return A.subgraph(nodes).copy()


def network_metrics(N: nx.DiGraph, max_cycle_len: int, cycle_cap: int = 5000) -> tuple[dict, list[int]]:
    sizes = sorted((len(c) for c in nx.weakly_connected_components(N)), reverse=True)
    n_cycles, capped = count_cycles(N, max_cycle_len, cycle_cap)
    metrics = {
        "nodes": N.number_of_nodes(),
        "edges": N.number_of_edges(),
        "components": len(sizes),
        "largest_component": sizes[0] if sizes else 0,
        "cycles": n_cycles,
        "cycles_capped": capped,
        "total_flow": round(sum(d["total"] for _, _, d in N.edges(data=True)), 2),
        "fraud_accounts": sum(1 for _, d in N.nodes(data=True) if d.get("fraud")),
    }
    return metrics, sizes


def _reduction(before: float, after: float) -> float | None:
    return None if before == 0 else round(1 - after / before, 4)


def verdict_of(reduction: float | None, threshold: float) -> str:
    if reduction is None:
        return "resilient"
    if reduction >= threshold:
        return "collapsed"
    if reduction >= threshold / 2:
        return "partial"
    return "resilient"


def simulate_block(
    A: nx.DiGraph,
    account_ids: list[str],
    scope: str = "component",
    radius: int = 2,
    max_cycle_len: int = 6,
    collapse_threshold: float = 0.5,
) -> dict:
    """Lève KeyError(liste) si un compte est inconnu ou déjà bloqué. Ne modifie pas A."""
    missing = [a for a in account_ids if a not in A]
    if missing:
        raise KeyError(missing)
    targets = set(account_ids)
    N = select_network(A, targets, scope, radius)
    before, _ = network_metrics(N, max_cycle_len)
    N_after = N.copy()
    N_after.remove_nodes_from(targets)
    after, sizes_after = network_metrics(N_after, max_cycle_len)
    reductions = {
        "largest_component": _reduction(before["largest_component"], after["largest_component"]),
        "edges": _reduction(before["edges"], after["edges"]),
        "cycles": _reduction(before["cycles"], after["cycles"]),
        "total_flow": _reduction(before["total_flow"], after["total_flow"]),
    }
    verdict = verdict_of(reductions["largest_component"], collapse_threshold)
    return {
        "targets": account_ids,
        "targets_in_network": [t for t in account_ids if t in N],
        "scope": scope,
        "before": before,
        "after": after,
        "reductions": reductions,
        "verdict": verdict,
        "collapsed": verdict == "collapsed",
        "top_components_after": sizes_after[:5],
        "persisted": False,
    }


def _pick(N: nx.DiGraph, strategy: str, risk_scores: dict[str, float] | None) -> str:
    if strategy == "degree":
        scores = dict(N.degree())
    elif strategy == "betweenness":
        scores = nx.betweenness_centrality(N, k=min(200, N.number_of_nodes()), seed=0)
    else:  # risk
        scores = {n: (risk_scores or {}).get(n, 0.0) for n in N}
    return max(scores, key=lambda n: (scores[n], n))


def greedy_dismantle(
    A: nx.DiGraph,
    k: int,
    strategy: str,
    seed_account: str | None = None,
    risk_scores: dict[str, float] | None = None,
    collapse_threshold: float = 0.5,
) -> dict:
    """Retire un par un les k comptes les plus « critiques » du réseau et suit la fragmentation."""
    comps = sorted(nx.weakly_connected_components(A), key=len, reverse=True)
    if not comps:
        raise ValueError("Graphe vide")
    if seed_account is not None:
        if seed_account not in A:
            raise KeyError([seed_account])
        comp = next(c for c in comps if seed_account in c)
    else:
        comp = comps[0]
    N = A.subgraph(comp).copy()
    initial = N.number_of_nodes()
    steps = []
    for i in range(1, k + 1):
        if N.number_of_nodes() <= 2:
            break
        node = _pick(N, strategy, risk_scores)
        N.remove_node(node)
        sizes = sorted((len(c) for c in nx.weakly_connected_components(N)), reverse=True)
        steps.append(
            {
                "step": i,
                "removed": node,
                "largest_component": sizes[0] if sizes else 0,
                "components": len(sizes),
                "nodes_remaining": N.number_of_nodes(),
            }
        )
    final_largest = steps[-1]["largest_component"] if steps else initial
    reduction = _reduction(initial, final_largest)
    return {
        "strategy": strategy,
        "initial_nodes": initial,
        "initial_largest_component": initial,
        "final_largest_component": final_largest,
        "reduction": reduction,
        "verdict": verdict_of(reduction, collapse_threshold),
        "steps": steps,
    }
