"""Crée le schéma puis charge comptes.csv.gz et transactions.csv.gz.

  python scripts/charger.py                    ajoute ou met à jour (sans doublon)
  python scripts/charger.py --reset            vide d'abord les comptes, transactions et alertes
  python scripts/charger.py --dossier CHEMIN   autre dossier contenant les deux fichiers
"""
import argparse
import csv
import gzip
import time
import unicodedata
from pathlib import Path

from commun import DONNEES, connexion, executer

LOT = 5000


def sans_accent(texte: str) -> str:
    decompose = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in decompose if unicodedata.category(c) != "Mn")


def verite(valeur: str):
    """1 -> vrai, 0 -> faux, vide -> inconnu."""
    return {"1": True, "0": False}.get(valeur)


def compte(l: dict) -> dict:
    return {
        "id": l["id"], "nom": l["nom"], "type": l["type"], "banque": l["banque"] or None, "pays": l["pays"] or None,
        "recherche": sans_accent(f"{l['id']} {l['nom']}"),
        "date_ouverture": l["date_ouverture"] or None,
        "verite_fraude": verite(l["verite_fraude"]), "verite_schemas": l["verite_schemas"].split("|") if l["verite_schemas"] else [],
    }


def transaction(l: dict) -> dict:
    montant, montant_eur = float(l["montant"]), float(l["montant_eur"])
    if montant <= 0 or montant_eur <= 0:
        raise ValueError(f"Montant invalide pour la transaction {l['id']}")
    return {
        "id": l["id"], "source": l["source"], "cible": l["cible"], "date": l["date"],
        "montant": montant, "devise": l["devise"], "montant_eur": montant_eur,
        "format": l["format"],
        "verite_fraude": verite(l["verite_fraude"]),
    }


def lots(fichier: Path, convertir):
    with gzip.open(fichier, "rt", encoding="utf-8", newline="") as f:
        lot = []
        for ligne in csv.DictReader(f):
            lot.append(convertir(ligne))
            if len(lot) == LOT:
                yield lot
                lot = []
        if lot:
            yield lot


def vider(session) -> None:
    """Supprime uniquement ce que ce projet a créé, par paquets pour ménager la mémoire."""
    session.run("MATCH ()-[t:TRANSACTION|LIEN_PONCTUEL]->() CALL (t) { DELETE t } IN TRANSACTIONS OF 20000 ROWS").consume()
    for label in ("Alerte", "MesureRobustesse", "Compte"):
        session.run(
            f"MATCH (n:{label}) CALL (n) {{ DETACH DELETE n }} IN TRANSACTIONS OF 10000 ROWS"
        ).consume()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reset", action="store_true")
    p.add_argument("--dossier", type=Path, default=DONNEES)
    a = p.parse_args()
    debut = time.time()
    with connexion() as driver, driver.session() as s:
        if a.reset:
            vider(s)
        executer(s, "01_schema.cypher")
        nb_comptes = nb_tx = lues = 0
        for lot in lots(a.dossier / "comptes.csv.gz", compte):
            executer(s, "02_comptes.cypher", lignes=lot)
            nb_comptes += len(lot)
        for lot in lots(a.dossier / "transactions.csv.gz", transaction):
            nb_tx += executer(s, "03_transactions.cypher", lignes=lot)[0][0]["chargees"]
            lues += len(lot)
            if lues % 100000 == 0:
                print(f"  {lues} transactions...", flush=True)
    if nb_tx != lues:
        raise SystemExit(f"ERREUR : {lues - nb_tx} transactions citent un compte absent de comptes.csv.gz")
    print(f"{nb_comptes} comptes et {nb_tx} transactions chargés en {time.time() - debut:.1f} s")


if __name__ == "__main__":
    main()
