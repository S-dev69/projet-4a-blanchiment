"""Mesure la robustesse du graphe complet (thème du projet tutoré).

On retire progressivement des comptes, soit les hubs d'abord, soit au hasard, et on mesure :
  - la part des comptes restants encore reliés dans le plus grand morceau (WCC) ;
  - la stabilité des communautés de Louvain, de 0 (rien à voir) à 1 (identiques).
Un réseau robuste au hasard mais fragile quand on vise ses hubs dépend de quelques comptes-clés.
Les mesures sont enregistrées dans des nœuds (:MesureRobustesse), lus par l'API.

  python scripts/robustesse.py             base contenant l'extrait
  python scripts/robustesse.py --complet   base contenant tout le jeu IBM (4 minutes environ)

L'extrait exagère le rôle des hubs : il a été construit autour des partenaires des fraudeurs, dont
deux comptes géants. Avec l'extrait, on enregistre donc aussi les mesures déjà faites sur le jeu
complet (donnees/robustesse_complet.csv), qui sont les seules à citer comme résultat.
"""
import argparse
import csv
import math
import random
import time
from collections import Counter

from commun import DONNEES, connexion, executer

POURCENTAGES = [0, 0.1, 0.5, 1, 2, 5, 10, 20]
STRATEGIES = ("hubs", "hasard")


def similarite(a: dict, b: dict) -> float:
    """Information mutuelle normalisée entre deux découpages, sur les comptes présents dans les deux."""
    communs = a.keys() & b.keys()
    n = len(communs)
    ca, cb = Counter(a[i] for i in communs), Counter(b[i] for i in communs)
    paires = Counter((a[i], b[i]) for i in communs)
    ha = -sum(x / n * math.log(x / n) for x in ca.values())
    hb = -sum(x / n * math.log(x / n) for x in cb.values())
    if ha + hb == 0:
        return 1.0
    mutuelle = sum(x / n * math.log(x * n / (ca[i] * cb[j])) for (i, j), x in paires.items())
    return max(0.0, min(1.0, 2 * mutuelle / (ha + hb)))


def mesurer(session, graphe: str) -> tuple[dict, dict]:
    w = session.run(
        "CALL gds.wcc.stats($g) YIELD componentCount, componentDistribution "
        "RETURN componentCount AS morceaux, componentDistribution.max AS plus_grand", g=graphe).single().data()
    communautes = {l["n"]: l["c"] for l in session.run(
        "CALL gds.louvain.stream($g, {relationshipWeightProperty: 'montant_eur', concurrency: 1}) "
        "YIELD nodeId, communityId RETURN nodeId AS n, communityId AS c", g=graphe)}
    return w, communautes


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--complet", action="store_true")
    jeu = "complet" if p.parse_args().complet else "extrait"
    debut = time.time()
    with connexion() as driver, driver.session() as s:
        ids = [l["id"] for l in s.run("MATCH (c:Compte) RETURN c.id AS id ORDER BY id")]
        random.Random(42).shuffle(ids)
        executer(s, "16_robustesse_rangs.cypher",
                 ordre_hasard=[{"id": x, "rang": i} for i, x in enumerate(ids, 1)])
        s.run("MATCH (m:MesureRobustesse) DELETE m").consume()
        depart, reference = mesurer(s, "robustesse")
        for strategie in STRATEGIES:
            for pourcentage in POURCENTAGES:
                retires = round(len(ids) * pourcentage / 100)
                w, communautes = depart, reference
                if retires:
                    s.run("CALL gds.graph.drop('robustesse_reste', false) YIELD graphName RETURN graphName").consume()
                    s.run("CALL gds.graph.filter('robustesse_reste', 'robustesse', $f, '*') YIELD nodeCount "
                          "RETURN nodeCount", f=f"n.rang_{strategie} > {retires}").consume()
                    w, communautes = mesurer(s, "robustesse_reste")
                mesure = {
                    "jeu": jeu, "strategie": strategie, "pourcentage": pourcentage, "retires": retires,
                    "morceaux": w["morceaux"], "plus_grand": w["plus_grand"],
                    "part_connectee": round(100 * w["plus_grand"] / (len(ids) - retires), 1),
                    "stabilite_communautes": round(similarite(reference, communautes), 3),
                }
                s.run("CREATE (m:MesureRobustesse) SET m = $m", m=mesure).consume()
                print(f"  {strategie:<7} -{pourcentage:>4} %  {mesure['part_connectee']:5.1f} % encore reliés, "
                      f"{mesure['morceaux']:>6} morceaux, communautés stables à {mesure['stabilite_communautes']:.2f}")
        if jeu == "extrait":
            with (DONNEES / "robustesse_complet.csv").open(encoding="utf-8", newline="") as f:
                for l in csv.DictReader(f):
                    mesure = {k: v if k == "strategie" else float(v) if "." in v else int(v) for k, v in l.items()}
                    s.run("CREATE (m:MesureRobustesse) SET m = $m", m={"jeu": "complet", **mesure}).consume()
        for g in ("robustesse_reste", "robustesse"):
            s.run("CALL gds.graph.drop($g, false) YIELD graphName RETURN graphName", g=g).consume()
    print(f"  Terminé en {time.time() - debut:.0f} s")


if __name__ == "__main__":
    main()
