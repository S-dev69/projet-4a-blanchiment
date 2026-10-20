"""Construction (paresseuse) du dépôt de graphe et du contexte d'analyse."""
from threading import Lock

from app.config import get_settings
from app.repositories.base import GraphRepository
from app.services.context import AnalysisContext
from app.services.risk import load_scorer

_ctx: AnalysisContext | None = None
_lock = Lock()


def build_repository() -> GraphRepository:
    s = get_settings()
    if s.graph_backend == "neo4j":
        from app.repositories.neo4j_repo import Neo4jGraphRepository

        return Neo4jGraphRepository(s.neo4j_uri, s.neo4j_user, s.neo4j_password, s.neo4j_database)
    if s.graph_backend == "memory":
        from app.repositories.memory import MemoryGraphRepository

        return MemoryGraphRepository()
    raise ValueError(f"GRAPH_BACKEND inconnu : {s.graph_backend!r} (attendu : memory | neo4j)")


def get_context() -> AnalysisContext:
    global _ctx
    if _ctx is None:
        with _lock:
            if _ctx is None:
                s = get_settings()
                _ctx = AnalysisContext(build_repository(), load_scorer(s.risk_scorer), s.max_graph_edges)
    return _ctx


def reset_context() -> None:
    global _ctx
    if _ctx is not None:
        _ctx.repo.close()
        _ctx = None
