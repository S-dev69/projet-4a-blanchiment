// Remise à zéro des RÉSULTATS d'analyse (les comptes et transactions restent),
// puis construction du graphe des liens ponctuels. Traité par paquets pour ménager la mémoire.
MATCH (a:Alerte) CALL (a) { DETACH DELETE a } IN TRANSACTIONS OF 1000 ROWS;

MATCH ()-[l:LIEN_PONCTUEL]->() CALL (l) { DELETE l } IN TRANSACTIONS OF 10000 ROWS;

MATCH (c:Compte)
CALL (c) {
  REMOVE c.score_risque, c.niveau_risque, c.facteurs_risque, c.score_base, c.communaute_id, c.composante_id,
         c.pagerank, c.intermediarite, c.intermediarite_suspecte, c.est_hub, c.boucle_id, c.longueur_boucle,
         c.taille_chaine, c.chaine_id, c.nb_relais, c.disperse, c.recoit_dispersion
} IN TRANSACTIONS OF 10000 ROWS;

// Volumes en euros et nombre de partenaires différents
MATCH (c:Compte)
CALL (c) {
  CALL (c) { OPTIONAL MATCH (c)<-[e:TRANSACTION]-(x)
             RETURN coalesce(sum(e.montant_eur), 0.0) AS entrant, count(DISTINCT x) AS nb_entrants }
  CALL (c) { OPTIONAL MATCH (c)-[s:TRANSACTION]->(y)
             RETURN coalesce(sum(s.montant_eur), 0.0) AS sortant, count(DISTINCT y) AS nb_sortants }
  SET c.volume_entrant = round(entrant, 2), c.volume_sortant = round(sortant, 2),
      c.degre_entrant = nb_entrants, c.degre_sortant = nb_sortants
} IN TRANSACTIONS OF 2000 ROWS;

// LIEN PONCTUEL : virement bancaire (ACH) entre deux comptes qui n'échangent presque jamais.
// Les relations normales (salaire, fournisseur, abonnement) se répètent. Le blanchiment passe
// surtout par des virements uniques : toute la détection travaille donc sur ces liens rares.
MATCH (a:Compte)
CALL (a) {
  MATCH (a)-[t:TRANSACTION]->(b:Compte)
  WITH a, b, collect(t) AS virements
  WHERE size(virements) <= $ponctuel.repetitions_max
  UNWIND virements AS t
  WITH a, b, t
  WHERE t.format IN $ponctuel.formats
    AND t.montant_eur >= $ponctuel.montant_min AND t.montant_eur <= $ponctuel.montant_max
  WITH a, b, sum(t.montant_eur) AS montant, count(t) AS nombre, min(t.date) AS date
  CREATE (a)-[:LIEN_PONCTUEL {montant_eur: round(montant, 2), nombre: nombre, date: date}]->(b)
} IN TRANSACTIONS OF 2000 ROWS;

MATCH (c:Compte)
CALL (c) {
  SET c.ponctuels_entrants = COUNT { (c)<-[:LIEN_PONCTUEL]-() },
      c.ponctuels_sortants = COUNT { (c)-[:LIEN_PONCTUEL]->() }
} IN TRANSACTIONS OF 10000 ROWS;
