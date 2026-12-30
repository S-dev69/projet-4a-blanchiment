// BOUCLES D'ARGENT : A -> B -> ... -> A, de n'importe quelle longueur.
// Les composantes fortement connexes (SCC) donnent directement les groupes où l'argent peut
// revenir à son départ, sans tester toutes les combinaisons de comptes.
CALL gds.graph.drop('liens_ponctuels', false) YIELD graphName RETURN graphName;

// Les très gros comptes sont écartés : ils relieraient artificiellement tout le monde
MATCH (a:Compte)
WHERE a.ponctuels_entrants <= $ponctuel.degre_max AND a.ponctuels_sortants <= $ponctuel.degre_max
OPTIONAL MATCH (a)-[:LIEN_PONCTUEL]->(b:Compte)
WHERE b.ponctuels_entrants <= $ponctuel.degre_max AND b.ponctuels_sortants <= $ponctuel.degre_max
RETURN gds.graph.project('liens_ponctuels', a, b) AS projection;

CALL gds.scc.write('liens_ponctuels', {writeProperty: 'boucle_id'})
YIELD componentCount RETURN componentCount;

CALL gds.graph.drop('liens_ponctuels') YIELD graphName RETURN graphName;

// Dans chaque groupe, on retient la boucle la plus longue :
// un lien A -> B refermé par le plus court chemin de B vers A
MATCH (c:Compte) WHERE c.boucle_id IS NOT NULL
WITH c.boucle_id AS groupe, collect(c) AS membres
WHERE size(membres) >= 2 AND size(membres) <= $boucle.taille_max
CALL (groupe, membres) {
  UNWIND membres AS a
  MATCH (a)-[:LIEN_PONCTUEL]->(b:Compte {boucle_id: groupe})
  MATCH chemin = shortestPath((b)-[:LIEN_PONCTUEL*1..30]->(a))
  WHERE all(n IN nodes(chemin) WHERE n.boucle_id = groupe)
  RETURN nodes(chemin) AS comptes ORDER BY length(chemin) DESC, a.id LIMIT 1
}
FOREACH (c IN comptes | SET c.longueur_boucle = size(comptes))
WITH groupe, comptes WHERE size(comptes) >= $boucle.longueur_min
CREATE (al:Alerte {id: 'BOUCLE-' + comptes[0].id, type: 'BOUCLE', statut: 'active', gravite: 'elevee',
  description: 'Boucle de ' + size(comptes) + ' comptes : ' +
    reduce(s = '', x IN comptes | s + x.id + ' -> ') + comptes[0].id})
WITH al, comptes
UNWIND range(0, size(comptes) - 1) AS i
WITH al, i, comptes[i] AS compte
CREATE (al)-[:CONCERNE {ordre: i, role: 'maillon'}]->(compte);

MATCH (c:Compte) WHERE c.boucle_id IS NOT NULL REMOVE c.boucle_id;
