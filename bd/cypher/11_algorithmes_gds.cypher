// ALGORITHMES GDS sur le graphe complet. Les résultats sont écrits sur les nœuds (mode write).
CALL gds.graph.drop('blanchiment', false) YIELD graphName RETURN graphName;

// Les virements répétés entre deux comptes sont fusionnés en une arête pondérée par leur somme.
CALL gds.graph.project('blanchiment', 'Compte', {
  FLUX:       {type: 'TRANSACTION', orientation: 'NATURAL',
               properties: {montant_eur: {property: 'montant_eur', aggregation: 'SUM'}}},
  PONCTUEL:   {type: 'LIEN_PONCTUEL', orientation: 'UNDIRECTED', properties: 'montant_eur'}
}) YIELD graphName, nodeCount, relationshipCount
RETURN graphName, nodeCount, relationshipCount;

// Où l'argent s'accumule
CALL gds.pageRank.write('blanchiment', {
  relationshipTypes: ['FLUX'], relationshipWeightProperty: 'montant_eur', writeProperty: 'pagerank'
}) YIELD nodePropertiesWritten RETURN nodePropertiesWritten AS pagerank;

// Par où l'argent passe : les comptes-hubs. Estimation sur un échantillon de départs,
// car le calcul exact serait trop long sur un grand graphe.
MATCH (c:Compte)
WITH count(c) AS total
CALL gds.betweenness.write('blanchiment', {
  relationshipTypes: ['FLUX'], writeProperty: 'intermediarite', samplingSeed: 42,
  samplingSize: CASE WHEN total < $hub.echantillon THEN total ELSE $hub.echantillon END
}) YIELD nodePropertiesWritten RETURN nodePropertiesWritten AS intermediarite;

MATCH (c:Compte)
WITH percentileCont(c.intermediarite, $hub.percentile) AS limite
MATCH (c:Compte) WHERE c.intermediarite > 0 AND c.intermediarite >= limite
SET c.est_hub = true;

// Morceaux déconnectés du réseau
CALL gds.wcc.write('blanchiment', {
  relationshipTypes: ['FLUX'], writeProperty: 'composante_id'
}) YIELD componentCount RETURN componentCount;

// Communautés reliées par des virements ponctuels (concurrency 1 : résultat plus stable)
CALL gds.louvain.write('blanchiment', {
  relationshipTypes: ['PONCTUEL'], relationshipWeightProperty: 'montant_eur',
  concurrency: 1, writeProperty: 'communaute_id'
}) YIELD communityCount, modularity RETURN communityCount, modularity;

CALL gds.graph.drop('blanchiment') YIELD graphName RETURN graphName;
