// AUTRES SCHÉMAS CLASSIQUES, sur les liens ponctuels.

// --- Dispersion : un compte envoie de l'argent à beaucoup de comptes inhabituels
MATCH (s:Compte)
WHERE s.ponctuels_sortants >= $dispersion.nb_beneficiaires AND s.ponctuels_sortants <= $ponctuel.degre_max
MATCH (s)-[l:LIEN_PONCTUEL]->(b:Compte)
WITH s, collect(b) AS beneficiaires, sum(l.montant_eur) AS total
SET s.disperse = true
CREATE (al:Alerte {id: 'DISPERSION-' + s.id, type: 'DISPERSION', statut: 'active', gravite: 'elevee',
  montant: round(total, 2),
  description: s.id + ' disperse son argent vers ' + size(beneficiaires) + ' comptes inhabituels'})
CREATE (al)-[:CONCERNE {ordre: 0, role: 'source'}]->(s)
WITH al, beneficiaires
UNWIND range(0, size(beneficiaires) - 1) AS i
WITH al, i, beneficiaires[i] AS b
SET b.recoit_dispersion = true
CREATE (al)-[:CONCERNE {ordre: i + 1, role: 'beneficiaire'}]->(b);

// --- Relais : une source, plusieurs intermédiaires, une même destination
MATCH (m:Compte)
WHERE m.ponctuels_entrants > 0 AND m.ponctuels_sortants > 0
  AND m.ponctuels_entrants <= $ponctuel.degre_max AND m.ponctuels_sortants <= $ponctuel.degre_max
MATCH (s:Compte)-[:LIEN_PONCTUEL]->(m)-[:LIEN_PONCTUEL]->(d:Compte)
WHERE s <> d
WITH s, d, collect(m) AS intermediaires
WHERE size(intermediaires) >= $relais.nb_intermediaires
CREATE (al:Alerte {id: 'RELAIS-' + s.id + '-' + d.id, type: 'RELAIS', statut: 'active', gravite: 'elevee',
  description: s.id + ' paie ' + d.id + ' en passant par ' + size(intermediaires) + ' intermédiaires'})
WITH al, [s] + intermediaires + [d] AS comptes
UNWIND range(0, size(comptes) - 1) AS i
WITH al, i, comptes[i] AS c, size(comptes) - 1 AS dernier
CREATE (al)-[:CONCERNE {ordre: i,
  role: CASE i WHEN 0 THEN 'source' WHEN dernier THEN 'destination' ELSE 'intermediaire' END}]->(c);

MATCH (al:Alerte {type: 'RELAIS'})-[:CONCERNE]->(c:Compte)
WITH c, count(al) AS nb SET c.nb_relais = nb;

// --- Chaîne : beaucoup de comptes de passage (qui reçoivent et renvoient) reliés entre eux
CALL gds.graph.drop('passages', false) YIELD graphName RETURN graphName;

MATCH (a:Compte)
OPTIONAL MATCH (a)-[:LIEN_PONCTUEL]->(b:Compte)
WHERE a.ponctuels_entrants > 0 AND a.ponctuels_sortants > 0 AND b.ponctuels_sortants > 0
  AND a.ponctuels_entrants <= $ponctuel.degre_max AND a.ponctuels_sortants <= $ponctuel.degre_max
  AND b.ponctuels_entrants <= $ponctuel.degre_max AND b.ponctuels_sortants <= $ponctuel.degre_max
RETURN gds.graph.project('passages', a, b) AS projection;

CALL gds.wcc.write('passages', {writeProperty: 'chaine_id', minComponentSize: $chaine.taille_min})
YIELD componentCount RETURN componentCount;

CALL gds.graph.drop('passages') YIELD graphName RETURN graphName;

MATCH (c:Compte) WHERE c.chaine_id IS NOT NULL
WITH c.chaine_id AS chaine, collect(c) AS membres
UNWIND membres AS c
SET c.taille_chaine = size(membres)
REMOVE c.chaine_id;
