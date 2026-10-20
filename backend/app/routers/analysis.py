from fastapi import APIRouter, Depends, HTTPException, Query

from app.deps import get_context
from app.schemas import CyclesResponse, GraphOut, HubOut, RiskLevel, RiskOut
from app.services.context import AnalysisContext, risk_to_dict
from app.services.cycles import find_cycles
from app.services.graph_view import build_graph_view
from app.services.hubs import get_hubs

router = APIRouter(tags=["analyse"])


@router.get("/analysis/hubs", response_model=list[HubOut], summary="Comptes les plus connectés (hubs)")
def hubs(
    limit: int = Query(20, ge=1, le=200),
    min_degree: int = Query(2, ge=1, description="Nb minimum de contreparties distinctes (entrantes + sortantes)"),
    include_blocked: bool = Query(False),
    ctx: AnalysisContext = Depends(get_context),
):
    return get_hubs(ctx, limit, min_degree, include_blocked)


@router.get("/analysis/cycles", response_model=CyclesResponse, summary="Circuits de transactions (A→B→C→A)")
def cycles(
    min_len: int = Query(3, ge=2, le=8, description="Longueur minimale du circuit"),
    max_len: int = Query(6, ge=2, le=8, description="Longueur maximale du circuit"),
    min_amount: float = Query(0, ge=0, description="Ignorer les liens dont le montant cumulé est inférieur"),
    min_uniformity: float = Query(0, ge=0, le=1, description="0.8 = ne garder que les circuits où l'argent tourne à l'identique"),
    limit: int = Query(50, ge=1, le=500),
    ctx: AnalysisContext = Depends(get_context),
):
    if min_len > max_len:
        raise HTTPException(422, "min_len doit être <= max_len")
    found, capped = find_cycles(ctx.active_graph(), min_len, max_len, min_amount, min_uniformity, limit)
    return {"count": len(found), "cycles": found, "scan_capped": capped}


@router.get("/analysis/risk", response_model=list[RiskOut], summary="Comptes classés par score de risque")
def risk_ranking(
    limit: int = Query(20, ge=1, le=500),
    level: RiskLevel | None = Query(None, description="Filtrer sur un niveau de risque"),
    ctx: AnalysisContext = Depends(get_context),
):
    scores = [r for r in ctx.risk().values() if level is None or r.level == level]
    scores.sort(key=lambda r: (-r.score, r.account_id))
    return [risk_to_dict(r) for r in scores[:limit]]


@router.get("/graph", response_model=GraphOut, summary="Sous-graphe à afficher (nœuds + arêtes)")
def graph(
    center: str | None = Query(None, description="Compte central ; sinon les comptes les plus à risque"),
    radius: int = Query(2, ge=1, le=5, description="Rayon en sauts autour de `center`"),
    limit: int = Query(200, ge=1, le=2000, description="Nombre maximum de nœuds renvoyés"),
    ctx: AnalysisContext = Depends(get_context),
):
    try:
        return build_graph_view(ctx, center, radius, limit)
    except KeyError:
        raise HTTPException(404, f"Compte inconnu ou bloqué : {center}") from None
