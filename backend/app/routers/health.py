from fastapi import APIRouter, Depends

from app.config import get_settings
from app.deps import get_context
from app.schemas import HealthOut, Stats
from app.services.context import AnalysisContext

router = APIRouter(tags=["système"])


@router.get("/health", response_model=HealthOut, summary="État du backend et de la base")
def health(ctx: AnalysisContext = Depends(get_context)):
    reachable = ctx.repo.ping()
    return {
        "status": "ok" if reachable else "degraded",
        "backend": get_settings().graph_backend,
        "database_reachable": reachable,
    }


@router.get("/stats", response_model=Stats, summary="Chiffres clés du graphe chargé")
def stats(ctx: AnalysisContext = Depends(get_context)):
    return ctx.repo.stats()
