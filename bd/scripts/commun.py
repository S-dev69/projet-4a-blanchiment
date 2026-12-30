"""Connexion à Neo4j et exécution des fichiers .cypher, partagées par tous les scripts."""
import json
import os
import re
import sys
from pathlib import Path

BD = Path(__file__).resolve().parent.parent
RACINE = BD.parent
DONNEES = BD / "donnees"
CYPHER = BD / "cypher"

for flux in (sys.stdout, sys.stderr):  # accents lisibles dans la console Windows
    if hasattr(flux, "reconfigure"):
        flux.reconfigure(encoding="utf-8", errors="replace")


def lire_env() -> dict:
    """Lit le .env de la racine s'il existe. Une variable d'environnement du système est prioritaire."""
    fichier = RACINE / ".env"
    valeurs = {"NEO4J_URI": "bolt://localhost:7687", "NEO4J_USER": "neo4j",
               "NEO4J_PASSWORD": "blanchiment2026", "NEO4J_DATABASE": "neo4j"}
    lignes = fichier.read_text(encoding="utf-8").splitlines() if fichier.exists() else []
    for ligne in lignes:
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            cle, valeur = ligne.split("=", 1)
            valeurs[cle.strip()] = valeur.strip()
    return {cle: os.environ.get(cle, valeur) for cle, valeur in valeurs.items()}


def parametres() -> dict:
    return json.loads((BD / "parametres.json").read_text(encoding="utf-8"))


def connexion():
    from neo4j import GraphDatabase

    env = lire_env()
    return GraphDatabase.driver(
        env["NEO4J_URI"],
        auth=(env["NEO4J_USER"], env["NEO4J_PASSWORD"]),
        database=env["NEO4J_DATABASE"],
        notifications_min_severity="OFF",
    )


def requetes(fichier: str) -> list[str]:
    """Découpe un .cypher en requêtes : chacune finit par un ';' en fin de ligne."""
    texte = (CYPHER / fichier).read_text(encoding="utf-8")
    texte = "\n".join(l for l in texte.splitlines() if not l.lstrip().startswith("//"))
    return [r.strip() for r in re.split(r";[ \t]*(?:\n|$)", texte) if r.strip()]


def executer(session, fichier: str, **params) -> list[list[dict]]:
    return [session.run(r, params).data() for r in requetes(fichier)]
