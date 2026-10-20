"""Contrat d'accès au graphe. Deux implémentations : mémoire (dev/tests) et Neo4j."""
from abc import ABC, abstractmethod
from typing import Iterable

import networkx as nx

from app.domain import Transaction


class GraphRepository(ABC):
    """Le graphe agrégé renvoyé par load_graph() est un nx.DiGraph :

    - nœud : attributs `blocked` (bool), `fraud` (bool, compte lié à une fraude connue)
    - arête u -> v : `count` (nb de transactions), `total` (montant cumulé),
      `max_amount`, `fraud` (bool, au moins une transaction frauduleuse)
    """

    def __init__(self) -> None:
        self._version = 0

    @property
    def version(self) -> int:
        """Incrémenté à chaque modification : sert à invalider les caches d'analyse."""
        return self._version

    def bump(self) -> None:
        self._version += 1

    @abstractmethod
    def ping(self) -> bool: ...

    @abstractmethod
    def clear(self) -> None: ...

    @abstractmethod
    def insert_transactions(self, txs: Iterable[Transaction]) -> int: ...

    @abstractmethod
    def finalize_ingestion(self) -> None:
        """Appelé une fois après l'ingestion (ex : propager le label fraude aux comptes)."""

    @abstractmethod
    def load_graph(self, max_edges: int | None = None) -> nx.DiGraph: ...

    @abstractmethod
    def top_degree(self, limit: int, min_degree: int, include_blocked: bool) -> list[dict]: ...

    @abstractmethod
    def set_blocked(self, account_id: str, blocked: bool) -> bool:
        """Renvoie False si le compte n'existe pas."""

    @abstractmethod
    def stats(self) -> dict: ...

    def close(self) -> None:  # pragma: no cover - rien à fermer par défaut
        return None


def limit_heaviest_edges(G: nx.DiGraph, max_edges: int | None) -> nx.DiGraph:
    """Garde les `max_edges` arêtes de plus gros montant (et les nœuds associés)."""
    if not max_edges or G.number_of_edges() <= max_edges:
        return G
    edges = sorted(G.edges(data=True), key=lambda e: e[2].get("total", 0.0), reverse=True)[:max_edges]
    H = nx.DiGraph()
    for u, v, d in edges:
        H.add_node(u, **G.nodes[u])
        H.add_node(v, **G.nodes[v])
        H.add_edge(u, v, **d)
    return H
