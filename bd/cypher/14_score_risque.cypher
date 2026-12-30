// SCORE DE RISQUE de 0 à 100 : somme de points, poids dans parametres.json.
// N'utilise JAMAIS les propriétés verite_* (réservées à l'évaluation).
// Le futur module IA n'aura qu'à réécrire score_risque et niveau_risque.

// --- 1er passage : comportement propre du compte
MATCH (c:Compte)
CALL (c) {
  WITH c, [
    CASE WHEN c.longueur_boucle >= $boucle.longueur_min THEN {points: $poids.boucle,
      texte: 'Maillon d\'une boucle d\'argent de ' + c.longueur_boucle + ' comptes'} END,
    CASE WHEN c.longueur_boucle < $boucle.longueur_min THEN {points: $poids.petite_boucle,
      texte: 'Petit aller-retour d\'argent entre ' + c.longueur_boucle + ' comptes'} END,
    CASE WHEN c.disperse THEN {points: $poids.source,
      texte: 'Disperse son argent vers ' + c.ponctuels_sortants + ' comptes inhabituels'} END,
    CASE WHEN c.recoit_dispersion THEN {points: $poids.beneficiaire,
      texte: 'Reçoit une part d\'une dispersion'} END,
    CASE WHEN c.nb_relais > 0 THEN {points: $poids.relais,
      texte: 'Participe à un schéma source, relais, destination'} END,
    CASE WHEN c.taille_chaine >= $chaine.taille_min THEN {points: $poids.chaine,
      texte: 'Compte de passage dans une chaîne de ' + c.taille_chaine + ' comptes'} END,
    CASE WHEN c.ponctuels_entrants >= $collecte.nb_payeurs AND c.ponctuels_entrants <= $ponctuel.degre_max
      THEN {points: $poids.collecte,
      texte: 'Reçoit de l\'argent de ' + c.ponctuels_entrants + ' comptes inhabituels'} END
  ] AS bruts
  WITH c, [f IN bruts WHERE f IS NOT NULL] AS facteurs
  SET c.score_base = reduce(s = 0, f IN facteurs | s + f.points),
      c.facteurs_risque = [f IN facteurs | f.texte + ' (+' + f.points + ')']
} IN TRANSACTIONS OF 10000 ROWS;

// --- 2e passage : lien ponctuel avec un compte déjà suspect, puis score final
MATCH (c:Compte)
CALL (c) {
  WITH c, c.ponctuels_entrants <= $ponctuel.degre_max AND c.ponctuels_sortants <= $ponctuel.degre_max
    AND EXISTS { (c)-[:LIEN_PONCTUEL]-(v:Compte) WHERE v.score_base >= $seuils.suspect } AS voisin
  WITH c, voisin, c.score_base + CASE WHEN voisin THEN $poids.voisinage ELSE 0 END AS brut
  WITH c, voisin, CASE WHEN brut > 100 THEN 100 ELSE brut END AS score
  SET c.score_risque = score,
      c.niveau_risque = CASE WHEN score >= $seuils.critique THEN 'critique'
                             WHEN score >= $seuils.suspect THEN 'eleve'
                             WHEN score >= $seuils.moyen THEN 'moyen' ELSE 'faible' END,
      c.facteurs_risque = c.facteurs_risque + CASE WHEN voisin
        THEN ['Virement ponctuel avec un compte suspect (+' + $poids.voisinage + ')'] ELSE [] END
} IN TRANSACTIONS OF 10000 ROWS;
