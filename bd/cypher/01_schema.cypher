// SCHÉMA : contraintes d'unicité et index. Rejouable sans risque (IF NOT EXISTS).

// --- Unicité (crée aussi l'index correspondant)
CREATE CONSTRAINT compte_id IF NOT EXISTS
FOR (c:Compte) REQUIRE c.id IS UNIQUE;

CREATE CONSTRAINT transaction_id IF NOT EXISTS
FOR ()-[t:TRANSACTION]-() REQUIRE t.id IS UNIQUE;

CREATE CONSTRAINT alerte_id IF NOT EXISTS
FOR (a:Alerte) REQUIRE a.id IS UNIQUE;

// --- Index du dashboard
CREATE INDEX compte_score IF NOT EXISTS FOR (c:Compte) ON (c.score_risque);
CREATE INDEX compte_communaute IF NOT EXISTS FOR (c:Compte) ON (c.communaute_id);
CREATE INDEX alerte_statut IF NOT EXISTS FOR (a:Alerte) ON (a.statut);

// --- Recherche par ID ou nom (CONTAINS)
CREATE TEXT INDEX compte_recherche IF NOT EXISTS FOR (c:Compte) ON (c.recherche);

// --- Requêtes par date
CREATE INDEX transaction_date IF NOT EXISTS FOR ()-[t:TRANSACTION]-() ON (t.date);

CALL db.awaitIndexes(120);
