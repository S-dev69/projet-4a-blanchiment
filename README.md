# Détection de blanchiment d'argent par graphe

Projet tutoré 4A. Les comptes bancaires sont des nœuds, les virements sont des flèches.

```
├── ai/                  module d'IA (à venir)
├── backend/             API FastAPI
├── bd/                  base Neo4j : schéma, données, algorithmes
├── frontend/            interface React
└── docker-compose.yml   lance tout le projet
```

## Démarrage

Prérequis : Docker démarré, avec au moins 4 Go de mémoire.

```bash
cp .env.example .env            # facultatif : ports, mot de passe, mémoire
docker compose up -d --build
docker compose logs -f bd-init  # suivre le premier chargement des données (quelques minutes)
```

Le backend et le frontend démarrent une fois la base chargée. Les démarrages suivants ne rechargent rien.

| Adresse | Contenu |
|---|---|
| http://localhost:5173 | le site |
| http://localhost:8000/docs | l'API |
| http://localhost:7474 | Neo4j Browser (`neo4j` / `blanchiment2026` par défaut) |

`docker compose down` arrête tout. Ajouter `-v` efface aussi la base.

## À savoir : le backend ne lit pas encore les données de `bd/`

Le backend cherche `(:Account)-[:TRANSFER]->(:Account)`, alors que la base contient
`(:Compte)-[:TRANSACTION]->(:Compte)`. L'API répond donc avec un graphe vide tant que
`backend/app/repositories/neo4j_repo.py` n'est pas adapté.

**Attention** : les routes `POST /api/data/synthetic`, `/load` et `/upload` vident par défaut toute la base Neo4j,
données de `bd/` comprises. Pour essayer l'API avec ces routes, mettre `GRAPH_BACKEND=memory` dans `.env`.
Pour recharger la base : `docker compose up -d`.

Détails : [bd/README.md](bd/README.md), [backend/README.md](backend/README.md), [backend/docs/API.md](backend/docs/API.md).
