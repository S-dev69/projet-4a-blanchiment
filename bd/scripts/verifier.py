"""Contrôle que la base est complète et cohérente. Code de sortie 1 si un contrôle échoue."""
from commun import connexion

INDEX_ATTENDUS = {
    "compte_id", "transaction_id", "alerte_id", "compte_score", "compte_communaute",
    "alerte_statut", "compte_recherche", "transaction_date",
}
# Chaque requête doit renvoyer 0 anomalie
ANOMALIES = {
    "Comptes sans id, nom ou type": "MATCH (c:Compte) WHERE c.id IS NULL OR c.nom IS NULL OR c.type IS NULL RETURN count(c)",
    "Transactions incomplètes": "MATCH ()-[t:TRANSACTION]->() WHERE t.id IS NULL OR t.montant IS NULL OR t.devise IS NULL OR t.montant_eur IS NULL OR t.date IS NULL OR t.format IS NULL RETURN count(t)",
    "Montants négatifs ou nuls": "MATCH ()-[t:TRANSACTION]->() WHERE t.montant <= 0 OR t.montant_eur <= 0 RETURN count(t)",
    "Virements vers soi-même": "MATCH (c:Compte)-[t:TRANSACTION]->(c) RETURN count(t)",
    "Scores absents ou hors de 0-100": "MATCH (c:Compte) WHERE c.score_risque IS NULL OR c.score_risque < 0 OR c.score_risque > 100 RETURN count(c)",
    "Résultats GDS absents": "MATCH (c:Compte) WHERE c.pagerank IS NULL OR c.intermediarite IS NULL OR c.communaute_id IS NULL OR c.composante_id IS NULL RETURN count(c)",
    "Alertes sans compte": "MATCH (a:Alerte) WHERE NOT (a)-[:CONCERNE]->(:Compte) RETURN count(a)",
    "Boucles qui ne bouclent pas": """
        MATCH (a:Alerte {type: 'BOUCLE'})-[r:CONCERNE]->(c:Compte)
        WITH a, c, r ORDER BY r.ordre
        WITH a, collect(c) AS m
        WHERE size(m) < 3 OR any(i IN range(0, size(m) - 1)
              WHERE NOT EXISTS { WITH m[i] AS x, m[(i + 1) % size(m)] AS y MATCH (x)-[:LIEN_PONCTUEL]->(y) })
        RETURN count(a)""",
}


def main() -> None:
    echecs = 0

    def controle(nom: str, ok: bool, detail="") -> None:
        nonlocal echecs
        echecs += not ok
        print(f"  [{'OK' if ok else 'ÉCHEC'}] {nom}{f' : {detail}' if detail != '' else ''}")

    with connexion() as driver, driver.session() as s:
        v = s.run("CALL dbms.components() YIELD versions RETURN versions[0] AS neo4j, "
                  "gds.version() AS gds, apoc.version() AS apoc").single()
        controle("Versions", True, f"Neo4j {v['neo4j']}, GDS {v['gds']}, APOC {v['apoc']}")
        actifs = {l["name"] for l in s.run("SHOW INDEXES YIELD name, state WHERE state = 'ONLINE' RETURN name")}
        controle("Contraintes et index", INDEX_ATTENDUS <= actifs,
                 f"manquants {sorted(INDEX_ATTENDUS - actifs)}" if INDEX_ATTENDUS - actifs else f"{len(INDEX_ATTENDUS)} en ligne")
        comptes = s.run("MATCH (c:Compte) RETURN count(c)").single()[0]
        transactions = s.run("MATCH ()-[t:TRANSACTION]->() RETURN count(t)").single()[0]
        controle("Données présentes", comptes > 0 and transactions > 0,
                 f"{comptes} comptes, {transactions} transactions")
        for nom, requete in ANOMALIES.items():
            nb = s.run(requete).single()[0]
            controle(nom, nb == 0, nb)
    if echecs:
        raise SystemExit(f"{echecs} contrôle(s) en échec")
    print("Base valide.")


if __name__ == "__main__":
    main()
