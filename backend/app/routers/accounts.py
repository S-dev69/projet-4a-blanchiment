from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_context
from app.schemas import AccountDetail, BlockResult
from app.services.context import AnalysisContext, risk_to_dict

router = APIRouter(prefix="/accounts", tags=["comptes"])


@router.get("/{account_id}", response_model=AccountDetail, summary="Détail d'un compte (risque + contreparties)")
def get_account(account_id: str, ctx: AnalysisContext = Depends(get_context)):
    G = ctx.graph()
    if account_id not in G:
        raise HTTPException(404, f"Compte inconnu : {account_id}")
    counterparties = [
        {"account_id": u, "direction": "in", "tx_count": d["count"], "total_amount": round(d["total"], 2)}
        for u, _, d in G.in_edges(account_id, data=True)
    ] + [
        {"account_id": v, "direction": "out", "tx_count": d["count"], "total_amount": round(d["total"], 2)}
        for _, v, d in G.out_edges(account_id, data=True)
    ]
    counterparties.sort(key=lambda c: -c["total_amount"])
    risk = ctx.risk().get(account_id)
    return {
        "account_id": account_id,
        "blocked": bool(G.nodes[account_id].get("blocked")),
        "known_fraud": bool(G.nodes[account_id].get("fraud")),
        "in_degree": G.in_degree(account_id),
        "out_degree": G.out_degree(account_id),
        "in_amount": round(float(G.in_degree(account_id, weight="total")), 2),
        "out_amount": round(float(G.out_degree(account_id, weight="total")), 2),
        "risk": risk_to_dict(risk) if risk else None,
        "counterparties": counterparties[:20],
    }


def _set_blocked(account_id: str, blocked: bool, ctx: AnalysisContext) -> dict:
    if not ctx.repo.set_blocked(account_id, blocked):
        raise HTTPException(404, f"Compte inconnu : {account_id}")
    return {"account_id": account_id, "blocked": blocked}


@router.post("/{account_id}/block", response_model=BlockResult, summary="Bloquer un compte (persistant)")
def block(account_id: str, ctx: AnalysisContext = Depends(get_context)):
    return _set_blocked(account_id, True, ctx)


@router.post("/{account_id}/unblock", response_model=BlockResult, summary="Débloquer un compte")
def unblock(account_id: str, ctx: AnalysisContext = Depends(get_context)):
    return _set_blocked(account_id, False, ctx)
