// ORDRES DE SUPPRESSION pour mesurer la robustesse du graphe complet.
// rang_hubs : du plus central au moins central. rang_hasard : ordre aléatoire fixé ($ordre_hasard).
MATCH (c:Compte)
WITH c ORDER BY c.intermediarite DESC, c.degre_entrant + c.degre_sortant DESC, c.id
WITH collect(c) AS comptes
UNWIND range(0, size(comptes) - 1) AS i
WITH comptes[i] AS c, i
SET c.rang_hubs = i + 1;

UNWIND $ordre_hasard AS l
MATCH (c:Compte {id: l.id})
SET c.rang_hasard = l.rang;

CALL gds.graph.drop('robustesse', false) YIELD graphName RETURN graphName;

CALL gds.graph.project('robustesse',
  {Compte: {properties: ['rang_hubs', 'rang_hasard']}},
  {TRANSACTION: {orientation: 'UNDIRECTED',
                 properties: {montant_eur: {property: 'montant_eur', aggregation: 'SUM'}}}}
) YIELD nodeCount RETURN nodeCount;
