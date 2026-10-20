"""Petits utilitaires de parcours de graphe orienté, vus comme non orienté."""
from itertools import chain

import networkx as nx


def undirected_bfs(G: nx.DiGraph, source: str, cutoff: int | None = None) -> dict[str, int]:
    """Distance (en nombre d'arêtes, sens ignoré) de `source` vers chaque nœud atteint."""
    seen = {source: 0}
    frontier = [source]
    depth = 0
    while frontier and (cutoff is None or depth < cutoff):
        depth += 1
        nxt = []
        for u in frontier:
            for v in chain(G.successors(u), G.predecessors(u)):
                if v not in seen:
                    seen[v] = depth
                    nxt.append(v)
        frontier = nxt
    return seen
