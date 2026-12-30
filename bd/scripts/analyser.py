"""Lance toutes les détections, calcule les scores et crée les alertes. Rejouable à volonté."""
import time

from commun import connexion, executer, parametres

ETAPES = [
    ("Préparation et liens ponctuels", "10_preparation.cypher"),
    ("PageRank, intermédiarité, WCC, Louvain", "11_algorithmes_gds.cypher"),
    ("Boucles d'argent", "12_boucles.cypher"),
    ("Dispersions, relais, chaînes", "13_schemas.cypher"),
    ("Score de risque", "14_score_risque.cypher"),
    ("Hubs du réseau suspect", "15_reseau_suspect.cypher"),
]


def main() -> None:
    params = parametres()
    with connexion() as driver, driver.session() as s:
        for nom, fichier in ETAPES:
            debut = time.time()
            executer(s, fichier, **params)
            print(f"  {nom:<42} {time.time() - debut:5.1f} s", flush=True)
        for l in s.run("MATCH (a:Alerte) RETURN a.type AS type, count(*) AS nb ORDER BY type"):
            print(f"  Alertes {l['type']:<10} {l['nb']}")


if __name__ == "__main__":
    main()
