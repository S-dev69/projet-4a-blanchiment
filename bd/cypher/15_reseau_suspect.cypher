// HUBS DU RÉSEAU DE FRAUDE : intermédiarité recalculée entre comptes suspects seulement.
// L'intermédiarité globale repère les comptes très connectés de toute la banque ; celle-ci repère
// ceux qui tiennent ensemble le réseau suspect, donc les bonnes cibles à neutraliser.
CALL gds.graph.drop('reseau_suspect', false) YIELD graphName RETURN graphName;

// (le premier compte est ajouté pour que le graphe existe même sans aucun suspect)
MATCH (x:Compte) WITH min(x.id) AS premier
MATCH (a:Compte) WHERE a.score_risque >= $seuils.suspect OR a.id = premier
OPTIONAL MATCH (a)-[:LIEN_PONCTUEL]->(b:Compte)
WHERE a.score_risque >= $seuils.suspect AND b.score_risque >= $seuils.suspect
RETURN gds.graph.project('reseau_suspect', a, b, {}, {undirectedRelationshipTypes: ['*']}) AS projection;

CALL gds.betweenness.write('reseau_suspect', {writeProperty: 'intermediarite_suspecte'})
YIELD nodePropertiesWritten RETURN nodePropertiesWritten;

CALL gds.graph.drop('reseau_suspect') YIELD graphName RETURN graphName;

// Une alerte pour les 5 % de suspects les plus centraux
MATCH (c:Compte) WHERE c.score_risque >= $seuils.suspect
WITH percentileCont(c.intermediarite_suspecte, 0.95) AS limite, collect(c) AS suspects
UNWIND suspects AS c
WITH c, limite WHERE c.intermediarite_suspecte > 0 AND c.intermediarite_suspecte >= limite
CREATE (:Alerte {id: 'HUB-' + c.id, type: 'HUB', statut: 'active', gravite: 'elevee',
  description: c.id + ' relie une grande partie de son réseau suspect (score ' + c.score_risque + ')'})
  -[:CONCERNE {ordre: 0, role: 'hub'}]->(c);
