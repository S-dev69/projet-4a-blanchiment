import io
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile

from app.config import get_settings
from app.deps import get_context
from app.schemas import IngestResponse, LoadRequest, SyntheticRequest
from app.services.context import AnalysisContext
from app.services.ingestion import ingest, iter_generic, iter_paysim, validated
from app.services.synthetic import generate_synthetic

router = APIRouter(prefix="/data", tags=["données"])


def _response(ctx: AnalysisContext, n: int) -> dict:
    return {"transactions_loaded": n, "stats": ctx.repo.stats()}


@router.post("/synthetic", response_model=IngestResponse, summary="Charger le jeu de démonstration synthétique")
def load_synthetic(req: SyntheticRequest | None = None, ctx: AnalysisContext = Depends(get_context)):
    req = req or SyntheticRequest()
    if req.reset:
        ctx.repo.clear()
    n = ingest(ctx.repo, generate_synthetic(req.seed), get_settings().batch_size)
    return _response(ctx, n)


@router.post("/load", response_model=IngestResponse, summary="Charger un CSV présent dans le dossier de données du serveur")
def load_file(req: LoadRequest, ctx: AnalysisContext = Depends(get_context)):
    data_dir = Path(get_settings().data_dir).resolve()
    path = (data_dir / req.filename).resolve()
    if not path.is_relative_to(data_dir) or not path.is_file():
        raise HTTPException(404, f"Fichier introuvable dans {data_dir} : {req.filename}")
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            txs = validated(
                iter_paysim(f, req.limit, set(req.tx_types) if req.tx_types else None)
                if req.format == "paysim"
                else iter_generic(f, req.limit)
            )
            if req.reset:
                ctx.repo.clear()
            n = ingest(ctx.repo, txs, get_settings().batch_size)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return _response(ctx, n)


@router.post("/upload", response_model=IngestResponse, summary="Envoyer un CSV (petits fichiers)")
def upload(
    file: UploadFile = File(...),
    fmt: Literal["paysim", "generic"] = Query("generic", alias="format"),
    reset: bool = Query(True),
    limit: int | None = Query(None, ge=1),
    ctx: AnalysisContext = Depends(get_context),
):
    try:
        text = file.file.read().decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise HTTPException(422, "Le fichier doit être un CSV encodé en UTF-8") from e
    f = io.StringIO(text, newline="")
    try:
        txs = validated(iter_paysim(f, limit) if fmt == "paysim" else iter_generic(f, limit))
        if reset:
            ctx.repo.clear()
        n = ingest(ctx.repo, txs, get_settings().batch_size)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return _response(ctx, n)


@router.post("/refresh", status_code=204, summary="Invalider le cache d'analyse (base modifiée hors de l'API)")
def refresh(ctx: AnalysisContext = Depends(get_context)):
    ctx.refresh()
