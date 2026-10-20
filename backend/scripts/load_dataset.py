"""Charge un CSV dans Neo4j (à lancer avec GRAPH_BACKEND=neo4j) :

    python -m scripts.load_dataset data/paysim.csv --format paysim --limit 500000 --types TRANSFER CASH_OUT

Pour de gros fichiers (PaySim = 6,3 M de lignes) c'est la voie recommandée, plutôt que l'API.
"""
import argparse

from app.config import get_settings
from app.deps import build_repository
from app.services.ingestion import ingest, iter_generic, iter_paysim


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("path")
    p.add_argument("--format", choices=["paysim", "generic"], default="paysim")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--types", nargs="*", default=None, help="PaySim : types de transactions à garder")
    p.add_argument("--keep", action="store_true", help="Ne pas vider la base avant chargement")
    args = p.parse_args()

    settings = get_settings()
    if settings.graph_backend != "neo4j":
        print("⚠ GRAPH_BACKEND != neo4j : le graphe en mémoire disparaît à la fin du script.")
    repo = build_repository()
    if not args.keep:
        repo.clear()
    with open(args.path, encoding="utf-8-sig", newline="") as f:
        txs = iter_paysim(f, args.limit, set(args.types) if args.types else None) if args.format == "paysim" else iter_generic(f, args.limit)
        n = ingest(repo, txs, settings.batch_size)
    print(f"{n} transactions chargées — {repo.stats()}")
    repo.close()


if __name__ == "__main__":
    main()
