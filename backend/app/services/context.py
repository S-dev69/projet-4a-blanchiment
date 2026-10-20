"""Contexte d'analyse : charge le graphe depuis le dépôt et met en cache les calculs lourds.

Le cache est invalidé automatiquement dès que le dépôt change (ingestion, blocage de compte...).
"""
import threading
from dataclasses import asdict

import networkx as nx

from app.repositories.base import GraphRepository
from app.services.risk import AccountFeatures, RiskScore, RiskScorer, extract_features


class AnalysisContext:
    def __init__(self, repo: GraphRepository, scorer: RiskScorer, max_edges: int | None = None) -> None:
        self.repo = repo
        self.scorer = scorer
        self.max_edges = max_edges
        self._cache: dict = {}
        self._cache_version = -1
        self._lock = threading.RLock()

    def _cached(self, key: str, factory):
        with self._lock:
            if self._cache_version != self.repo.version:
                self._cache.clear()
                self._cache_version = self.repo.version
            if key not in self._cache:
                self._cache[key] = factory()
            return self._cache[key]

    def graph(self) -> nx.DiGraph:
        """Graphe complet (comptes bloqués inclus)."""
        return self._cached("graph", lambda: self.repo.load_graph(self.max_edges))

    def active_graph(self) -> nx.DiGraph:
        """Graphe sans les comptes bloqués. NE PAS MODIFIER (vue partagée / mise en cache)."""

        def build():
            G = self.graph()
            return G.subgraph([n for n, d in G.nodes(data=True) if not d.get("blocked")])

        return self._cached("active", build)

    def features(self) -> dict[str, AccountFeatures]:
        return self._cached("features", lambda: extract_features(self.active_graph()))

    def risk(self) -> dict[str, RiskScore]:
        return self._cached("risk", lambda: self.scorer.score(self.features()))

    def refresh(self) -> None:
        """Force le rechargement depuis la base (ex : base modifiée par un autre processus)."""
        self.repo.bump()


def risk_to_dict(rs: RiskScore) -> dict:
    return asdict(rs)
