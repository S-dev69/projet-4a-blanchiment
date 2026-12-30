# API attendue par le front

Ce document décrit les routes que le front appelle et la forme des réponses. Les types TypeScript correspondants sont dans [`src/api/types.ts`](src/api/types.ts).

L'implémentation de référence est le dossier `backend/` (FastAPI) du projet `detection-blanchiment` : le front a été testé avec elle, et les exemples ci-dessous sont ses vraies réponses sur l'extrait de démonstration, raccourcies. Elle n'est pas encore dans ce dépôt.

## Tester avec le front

Démarrer le backend sur le port 8000, puis :

```
cd frontend
npm install
npm run dev     # http://localhost:5173
```

Node.js 20.19 ou plus récent. Backend et front du même côté (les deux sous Windows, ou les deux sous WSL).

## Conventions

- JSON, noms de champs en français. Une faute de nom casse l'écran concerné.
- En développement, le front appelle `/api/...` et Vite relaie vers `http://127.0.0.1:8000` **en retirant `/api`** : le backend expose donc `/stats`, pas `/api/stats`. Autre adresse : variable `API_URL`. Pas besoin de CORS dans ce montage ; si le front est un jour servi ailleurs, il faudra un proxy ou du CORS.
- Identifiant de compte : `^[A-Za-z0-9_-]{1,64}$`.
- Score : 0 à 100. Niveau : `faible`, `moyen`, `eleve`, `critique` (sans accent). Seuils actuels : 25, 50, 75.
- Montants en euros dans les champs `volume_*` et `total_eur`. Seul `transactions[].montant` est dans la devise d'origine (`devise`).
- Dates au format ISO, sans fuseau : `2022-09-11T19:16:00`.
- Le front abandonne une requête après 60 secondes.

## Résumé d'un compte

Ce même objet revient dans plusieurs réponses (appelé `Compte` plus bas) :

```json
{
  "id": "800051110",
  "nom": "Société de personnes 39",
  "type": "société de personnes",
  "pays": "SA",
  "score_risque": 100,
  "niveau_risque": "critique",
  "communaute_id": 38362
}
```

`pays` peut être `null`.

## Routes

| Route | Paramètres (défaut) | Écran |
|---|---|---|
| `GET /stats` | | Dashboard |
| `GET /accounts` | `search` (vide, 100 caractères max), `limit` 1 à 200 (50) | Recherche |
| `GET /accounts/{id}` | | Fiche compte |
| `GET /accounts/{id}/risk-score` | | aucun pour l'instant |
| `GET /accounts/{id}/subgraph` | `depth` 1 à 3 (1), `min_amount` ≥ 0 (0), `limit` 2 à 300 (80), `unusual_only` (false) | Fiche compte |
| `GET /hubs` | `limit` 1 à 100 (20), `suspects` (false) | Simulateur |
| `GET /communities` | `min_size` ≥ 1 (3), `limit` 1 à 100 (20) | Communautés |
| `GET /robustness` | | Robustesse |
| `GET /paths` | `source`, `target`, `blocked` répétable (50 max) | Robustesse |
| `POST /simulate/remove-hub` | corps JSON, voir plus bas | Simulateur |

### GET /stats

```jsonc
{
  "comptes": 64067,
  "comptes_suspects": 1209,      // score >= seuils.suspect
  "composantes": 147,
  "transactions": 730300,
  "volume_eur": 204112227218.71,
  "alertes_actives": 265,
  "alertes_par_type": [          // BOUCLE | DISPERSION | RELAIS | HUB, tri décroissant
    { "type": "RELAIS", "nombre": 98 },
    { "type": "DISPERSION", "nombre": 80 }
  ],
  "top_risques": [ /* 10 Compte */ ],
  "seuils": { "moyen": 25, "suspect": 50, "critique": 75 }
}
```

### GET /accounts?search=societe&limit=50

Tableau de `Compte`, du score le plus haut au plus bas. La recherche porte sur l'identifiant et le nom, sans tenir compte des majuscules ni des accents.

### GET /accounts/{id}

`Compte`, plus :

```jsonc
{
  "banque": "Spain Bank #9",
  "facteurs_risque": [           // affichés tels quels
    "Disperse son argent vers 15 comptes inhabituels (+50)",
    "Compte de passage dans une chaîne de 9 comptes (+25)"
  ],
  "est_hub": true,
  "pagerank": 1.009,
  "intermediarite": 2776.5,
  "volume_entrant": 108630.03,   // EUR
  "volume_sortant": 7780311.81,
  "degre_entrant": 12,           // nb de payeurs
  "degre_sortant": 16,           // nb de bénéficiaires
  "date_ouverture": null,        // vide sur ce jeu
  "alertes": [                   // max 20
    {
      "id": "DISPERSION-80154AAF0",
      "type": "DISPERSION",
      "gravite": "elevee",
      "description": "80154AAF0 disperse son argent vers 15 comptes inhabituels"
    }
  ],
  "transactions": [              // 100 dernières
    {
      "id": "T2313444",
      "date": "2022-09-11T19:16:00",
      "montant": 16896.52,
      "devise": "USD",
      "format": "ACH",
      "sens": "sortant",         // ou "entrant"
      "autre_id": "80010C0B0",
      "autre_nom": "Indépendant 61",
      "autre_score": 65
    }
  ]
}
```

### GET /accounts/{id}/risk-score

```json
{ "id": "80154AAF0", "score": 100, "niveau": "critique", "facteurs": ["Disperse son argent vers 15 comptes inhabituels (+50)"] }
```

### GET /accounts/{id}/subgraph

```jsonc
{
  "centre": "800051110",
  "tronque": false,              // true si limit atteinte
  "noeuds": [ /* Compte + distance (0 = centre) */ ],
  "liens": [
    { "source": "811A4DBD0", "cible": "800051110", "nombre": 1, "total_eur": 5176.55 }
  ]
}
```

`unusual_only=true` ne garde que les virements ponctuels (entre comptes qui n'échangent presque jamais), là où se cachent les schémas de fraude.

### GET /hubs?suspects=true&limit=30

Tableau trié par `intermediarite` décroissante. Avec `suspects=true`, ne garde que les comptes suspects et mesure l'intermédiarité dans le réseau suspect.

```json
[
  {
    "id": "80154AAF0",
    "nom": "Société de personnes 23675",
    "type": "société de personnes",
    "score_risque": 100,
    "niveau_risque": "critique",
    "intermediarite": 1781.0,
    "pagerank": 1.009,
    "degre": 28
  }
]
```

### GET /communities?limit=15

Communautés contenant au moins un compte suspect, de la plus risquée à la moins risquée.

```jsonc
[
  {
    "id": 14910,
    "taille": 9,
    "score_moyen": 93.3,
    "suspects": 9,
    "principaux": [              // max 5
      { "id": "800E25B20", "nom": "Entreprise 1803", "score_risque": 100, "niveau_risque": "critique" }
    ]
  }
]
```

### GET /robustness

Mesures calculées à l'avance (par `bd/scripts/robustesse.py`), toutes dans un seul tableau.

```jsonc
[
  {
    "jeu": "complet",            // ou "extrait"
    "strategie": "hubs",         // ou "hasard"
    "pourcentage": 0.1,          // % retirés
    "retires": 423,
    "morceaux": 21993,
    "plus_grand": 371371,
    "part_connectee": 87.9,      // % dans le plus gros morceau
    "stabilite_communautes": 0.975
  }
]
```

### GET /paths?source=8000DB3C0&target=8000E1590&blocked=811A65E30

Plus court trajet de l'argent, dans le sens des virements (15 virements au maximum), sans passer par les comptes bloqués.

```jsonc
{
  "bloques": ["811A65E30"],
  "comptes": [ /* Compte, départ -> arrivée */ ]   // null = pas de chemin (200)
}
```

### POST /simulate/remove-hub

Retire des comptes du réseau suspect, et ajoute au besoin des liens (les fraudeurs qui se réorganisent). La base n'est pas modifiée.

```jsonc
// Requête
{
  "account_ids": ["80154AAF0"],                                  // 1 à 20
  "added_links": [{ "source": "8000B8AB0", "target": "80006A5E0" }], // optionnel, max 20
  "min_score": 50                                                // optionnel, 1-100
}
```

```jsonc
// Réponse
{
  "neutralises": ["80154AAF0"],
  "ajouts": [{ "source": "8000B8AB0", "cible": "80006A5E0" }],   // "cible" ici, "target" en requête
  "avant": { "comptes": 74, "morceaux": 1, "plus_grand_morceau": 74, "comptes_isoles": 0, "volume_eur": 683746.22 },
  "apres": { "comptes": 73, "morceaux": 15, "plus_grand_morceau": 59, "comptes_isoles": 14, "volume_eur": 559778.89 },
  "perte_connexion_pct": 34.9,   // % de paires coupées, négatif si les ajouts rattachent d'autres comptes
  "verdict": "Le réseau est affaibli : une partie des comptes est coupée du reste.",
  "noeuds": [ /* Compte + morceau_apres (null = retiré) */ ],
  "liens": [ /* comme subgraph, avant neutralisation */ ]
}
```

## Erreurs

Le front affiche `detail` quand c'est une chaîne, et un message générique sinon.

| Code | Quand | `detail` |
|---|---|---|
| 404 | compte inconnu | `"Compte introuvable"` ou `"Compte introuvable : X"` |
| 422 | règle non respectée (départ = arrivée, compte bloqué aux extrémités, lien vers un compte neutralisé) | chaîne |
| 422 | paramètre invalide (validation FastAPI) | liste d'objets |
| 503 | Neo4j ne répond pas | `"La base Neo4j ne répond pas. Est-elle démarrée et installée ?"` |

## Pas couvert

Le front n'a pas d'écran « liste des alertes », « détail d'une transaction » ni « graphe de tout le réseau » : aucune route ne fournit ces données. Si on veut l'un d'eux, il faut d'abord se mettre d'accord sur la route.

La documentation interactive du backend de référence est sur `http://localhost:8000/docs`.
