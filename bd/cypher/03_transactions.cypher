// CHARGEMENT DES TRANSACTIONS, par lots ($lignes). MERGE : rejouable sans doublon.
UNWIND $lignes AS l
MATCH (source:Compte {id: l.source})
MATCH (cible:Compte {id: l.cible})
MERGE (source)-[t:TRANSACTION {id: l.id}]->(cible)
SET t.montant = l.montant,
    t.devise = l.devise,
    t.montant_eur = l.montant_eur,
    t.date = localdatetime(l.date),
    t.format = l.format,
    t.verite_fraude = l.verite_fraude
RETURN count(t) AS chargees;
