// À copier-coller une par une dans Neo4j Browser (http://localhost:7474). Lecture seule.

// 1. Les 20 comptes les plus risqués
MATCH (c:Compte) RETURN c.id, c.nom, c.type, c.score_risque, c.facteurs_risque
ORDER BY c.score_risque DESC, c.id LIMIT 20;

// 2. Voir cinq boucles d'argent
MATCH (al:Alerte {type: 'BOUCLE'}) WITH al LIMIT 5
MATCH (al)-[:CONCERNE]->(a:Compte)-[l:LIEN_PONCTUEL]->(b:Compte)<-[:CONCERNE]-(al) RETURN a, l, b;

// 3. Le réseau suspect
MATCH p = (a:Compte)-[:LIEN_PONCTUEL]->(b:Compte)
WHERE a.score_risque >= 50 AND b.score_risque >= 50 RETURN p LIMIT 300;

// 4. Les hubs du réseau suspect (à tester dans le simulateur)
MATCH (c:Compte) WHERE c.intermediarite_suspecte > 0
RETURN c.id, c.nom, c.type, c.intermediarite_suspecte, c.score_risque
ORDER BY c.intermediarite_suspecte DESC LIMIT 20;

// 5. Robustesse du graphe : hubs retirés contre comptes retirés au hasard
MATCH (m:MesureRobustesse)
RETURN m.strategie, m.pourcentage, m.part_connectee, m.morceaux, m.stabilite_communautes
ORDER BY m.strategie, m.pourcentage;

// 6. Schéma de la base
CALL db.schema.visualization();
