from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_context
from app.schemas import BlockRequest, BlockResponse, DismantleRequest, DismantleResponse
from app.services.context import AnalysisContext
from app.services.simulation import greedy_dismantle, simulate_block

router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.post("/block", response_model=BlockResponse, summary="Simuler le blocage de comptes")
def block(req: BlockRequest, ctx: AnalysisContext = Depends(get_context)):
    try:
        result = simulate_block(
            ctx.active_graph(), req.account_ids, req.scope, req.radius, req.max_cycle_len, req.collapse_threshold
        )
    except KeyError as e:
        raise HTTPException(404, f"Comptes inconnus ou déjà bloqués : {e.args[0]}") from None
    if req.persist:
        for a in req.account_ids:
            ctx.repo.set_blocked(a, True)
        result["persisted"] = True
    return result


@router.post("/dismantle", response_model=DismantleResponse, summary="Démantèlement glouton du réseau (k comptes)")
def dismantle(req: DismantleRequest, ctx: AnalysisContext = Depends(get_context)):
    risk_scores = {k: v.score for k, v in ctx.risk().items()} if req.strategy == "risk" else None
    try:
        return greedy_dismantle(
            ctx.active_graph(), req.k, req.strategy, req.seed_account, risk_scores, req.collapse_threshold
        )
    except KeyError as e:
        raise HTTPException(404, f"Compte inconnu ou bloqué : {e.args[0]}") from None
    except ValueError as e:
        raise HTTPException(409, str(e)) from e
