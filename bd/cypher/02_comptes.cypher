// CHARGEMENT DES COMPTES, par lots ($lignes). MERGE : rejouable sans doublon.
UNWIND $lignes AS l
MERGE (c:Compte {id: l.id})
SET c.nom = l.nom,
    c.recherche = l.recherche,
    c.type = l.type,
    c.banque = l.banque,
    c.pays = l.pays,
    c.date_ouverture = date(l.date_ouverture),
    c.verite_fraude = l.verite_fraude,
    c.verite_schemas = l.verite_schemas;
