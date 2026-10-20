"""Lecture de jeux de données CSV et chargement dans le graphe."""
import csv
from datetime import datetime
from itertools import chain, islice
from typing import Iterable, Iterator, TextIO

from app.domain import Transaction
from app.repositories.base import GraphRepository

PAYSIM_REQUIRED = {"step", "type", "amount", "nameOrig", "nameDest", "isFraud"}
GENERIC_REQUIRED = {"src", "dst"}
GENERIC_DEFAULT_MAP = {
    "tx_id": "tx_id",
    "src": "src",
    "dst": "dst",
    "amount": "amount",
    "step": "step",
    "type": "type",
    "is_fraud": "is_fraud",
}


def _to_bool(v) -> bool:
    return str(v).strip().lower() in {"1", "true", "t", "yes", "y"}


def _to_float(v, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _to_step(v) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        pass
    try:
        return int(datetime.fromisoformat(str(v)).timestamp())
    except (TypeError, ValueError):
        return 0


def _check_columns(fieldnames: list[str] | None, required: set[str]) -> None:
    missing = required - set(fieldnames or [])
    if missing:
        raise ValueError(f"Colonnes manquantes dans le CSV : {sorted(missing)}")


def iter_paysim(f: TextIO, limit: int | None = None, types: set[str] | None = None) -> Iterator[Transaction]:
    """PaySim (mobile money) : step,type,amount,nameOrig,...,nameDest,...,isFraud,isFlaggedFraud."""
    reader = csv.DictReader(f)
    _check_columns(reader.fieldnames, PAYSIM_REQUIRED)
    kept = 0
    for i, row in enumerate(reader):
        if types and row["type"] not in types:
            continue
        if limit is not None and kept >= limit:
            break
        kept += 1
        yield Transaction(
            tx_id=f"tx{i}",
            src=row["nameOrig"],
            dst=row["nameDest"],
            amount=_to_float(row["amount"]),
            step=_to_step(row["step"]),
            tx_type=row["type"],
            is_fraud=_to_bool(row["isFraud"]),
        )


def iter_generic(
    f: TextIO, limit: int | None = None, column_map: dict[str, str] | None = None
) -> Iterator[Transaction]:
    """CSV générique (ex : liste d'arêtes Bitcoin). Colonnes : src, dst (obligatoires),
    amount (défaut 1.0), tx_id, step, type, is_fraud (optionnelles). `column_map` renomme les colonnes."""
    cmap = {**GENERIC_DEFAULT_MAP, **(column_map or {})}
    reader = csv.DictReader(f)
    _check_columns(reader.fieldnames, {cmap["src"], cmap["dst"]})
    cols = set(reader.fieldnames or [])
    for i, row in enumerate(reader):
        if limit is not None and i >= limit:
            break
        yield Transaction(
            tx_id=row.get(cmap["tx_id"]) if cmap["tx_id"] in cols and row.get(cmap["tx_id"]) else f"tx{i}",
            src=row[cmap["src"]],
            dst=row[cmap["dst"]],
            amount=_to_float(row.get(cmap["amount"]), 1.0) if cmap["amount"] in cols else 1.0,
            step=_to_step(row.get(cmap["step"])) if cmap["step"] in cols else 0,
            tx_type=row.get(cmap["type"]) or "TRANSFER" if cmap["type"] in cols else "TRANSFER",
            is_fraud=_to_bool(row.get(cmap["is_fraud"])) if cmap["is_fraud"] in cols else False,
        )


def ingest(repo: GraphRepository, txs: Iterable[Transaction], batch_size: int = 5000) -> int:
    """Charge les transactions par lots. Ignore les auto-virements et montants négatifs."""
    it = (t for t in txs if t.src != t.dst and t.amount >= 0)
    total = 0
    while True:
        batch = list(islice(it, batch_size))
        if not batch:
            break
        total += repo.insert_transactions(batch)
    repo.finalize_ingestion()
    return total


def validated(txs: Iterator[Transaction]) -> Iterator[Transaction]:
    """Lit la 1re ligne pour lever ValueError (colonnes manquantes) AVANT toute modification de la base."""
    first = next(txs, None)
    return iter(()) if first is None else chain([first], txs)
