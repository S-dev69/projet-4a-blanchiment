# Backend — détection de blanchiment d'argent par graphe

API Python (FastAPI) du projet tutoré 4A. Les comptes sont les sommets, les transactions les arêtes.
Elle expose : détection de **hubs**, de **circuits** (A→B→C→A), un **score de risque** par compte,
et une **simulation de blocage** (« si on bloque ce compte, le réseau s'effondre-t-il ? »).

> **Frontend** : tout ce qu'il faut pour appeler l'API est dans **[`docs/API.md`](docs/API.md)**
> (+ Swagger interactif sur `/docs`, contrat dans `docs/openapi.json`). Inutile de lire le code.

## Démarrage rapide (sans Neo4j, avec données de démo)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env                                    # GRAPH_BACKEND=memory par défaut
uvicorn app.main:app --reload --port 8000
```
Puis charger le jeu de démonstration (contient un réseau frauduleux caché) :
```bash
curl -X POST http://localhost:8000/api/data/synthetic
curl "http://localhost:8000/api/analysis/risk?limit=5"
```
Swagger : <http://localhost:8000/docs>

## Avec Neo4j

```bash
docker compose up -d neo4j        # Neo4j sur bolt://localhost:7687, UI http://localhost:7474 (neo4j / blanchiment2026)
# dans .env : GRAPH_BACKEND=neo4j et NEO4J_PASSWORD=blanchiment2026
uvicorn app.main:app --reload --port 8000
```
Le `docker-compose.yml` est à la racine du projet.
(`docker compose up` lance aussi l'API dans un conteneur, déjà configurée pour Neo4j.)

### Charger un vrai jeu de données
- **PaySim** (mobile money, Kaggle « Synthetic Financial Datasets For Fraud Detection », colonne `isFraud`) :
  déposer le CSV dans `data/` puis
  ```bash
  python -m scripts.load_dataset data/PS_20174392719_1491204439457_log.csv --format paysim --types TRANSFER CASH_OUT --limit 500000
  ```
  Les fraudes PaySim ne sont que dans les `TRANSFER` et `CASH_OUT` ; le fichier complet fait 6,3 M de lignes, commencer par un `--limit`.
- **Bitcoin / autre liste d'arêtes** : CSV `src,dst[,amount,tx_id,step,type,is_fraud]` avec `--format generic`.
- Via l'API : `POST /api/data/load` (fichier du dossier `data/`) ou `POST /api/data/upload` (petit CSV).

Un exemple au format générique est fourni : `data/synthetic.csv` (régénérable : `python -m scripts.generate_synthetic`).

## Configuration (`.env`)

| Variable | Défaut | Rôle |
|---|---|---|
| `GRAPH_BACKEND` | `memory` | `memory` (dev/tests, perdu au redémarrage) ou `neo4j` |
| `NEO4J_URI` / `NEO4J_USER` / `NEO4J_PASSWORD` / `NEO4J_DATABASE` | `bolt://localhost:7687` / `neo4j` / `password` / `neo4j` | connexion Neo4j |
| `DATA_DIR` | `data` | dossier des CSV accessibles par `POST /api/data/load` |
| `RISK_SCORER` | `app.services.risk:HeuristicRiskScorer` | classe de scoring (voir « Brancher le module IA ») |
| `CORS_ORIGINS` | `http://localhost:5173,http://localhost:3000` | origines autorisées (frontend) |
| `MAX_GRAPH_EDGES` | `500000` | arêtes agrégées max chargées en mémoire pour les analyses (les plus lourdes en montant sont gardées) |
| `BATCH_SIZE` | `5000` | taille des lots d'insertion |

## Architecture

```
backend/
├── app/
│   ├── main.py            # application FastAPI, CORS, montage des routes sous /api
│   ├── config.py          # variables d'environnement
│   ├── deps.py            # fabrique du dépôt de graphe + contexte d'analyse
│   ├── domain.py          # Transaction
│   ├── schemas.py         # modèles de requêtes/réponses (= contrat de l'API)
│   ├── routers/           # health, data, accounts, analysis, simulation
│   ├── repositories/      # accès au graphe : base.py (contrat), memory.py, neo4j_repo.py
│   └── services/
│       ├── ingestion.py   # lecture CSV (PaySim / générique) + chargement par lots
│       ├── hubs.py        # hubs et pattern collector/distributor/relay
│       ├── cycles.py      # détection de circuits (networkx)
│       ├── risk.py        # features + scorer (point d'extension IA)
│       ├── simulation.py  # blocage simulé + démantèlement glouton
│       ├── graph_view.py  # sous-graphe pour l'affichage
│       ├── context.py     # chargement du graphe + cache invalidé à chaque modification
│       └── synthetic.py   # jeu de démonstration
├── scripts/               # load_dataset, generate_synthetic, export_openapi
├── tests/                 # pytest (21 tests, sans Neo4j)
├── docs/                  # API.md (guide frontend), openapi.json
├── data/                  # CSV (exemple synthétique fourni)
├── Dockerfile · requirements*.txt · .env.example
```

**Principe.** Un `GraphRepository` (mémoire ou Neo4j) stocke les transactions et fournit un graphe **agrégé**
(`networkx.DiGraph` : une arête par couple de comptes, avec `count`, `total`, `max_amount`, `fraud`).
Les analyses (circuits, risque, simulation) tournent sur ce graphe ; les hubs sont calculés directement en Cypher côté Neo4j.
Les résultats lourds sont mis en cache et recalculés seulement si les données changent (ingestion, blocage).

### Modèle Neo4j (pour l'équipe base de données)
```
(:Account {id: string UNIQUE, blocked: bool, fraud: bool})
(:Account)-[:TRANSFER {tx_id, amount: float, step: int, type: string, is_fraud: bool}]->(:Account)
```
Une relation par transaction. `Account.fraud` est posé après ingestion pour tout compte touchant une transaction `is_fraud = true`.
Contrainte d'unicité sur `Account.id` créée automatiquement.
Si le modèle évolue, seul `app/repositories/neo4j_repo.py` est à adapter.

## Brancher le module IA (score de risque)

L'API appelle un objet `RiskScorer` (`app/services/risk.py`) :
```python
from app.services.risk import AccountFeatures, RiskScore

class MonModele:
    def score(self, features: dict[str, AccountFeatures]) -> dict[str, RiskScore]:
        ...  # features[account_id] : degrés, montants entrant/sortant, pass_through, pagerank, circuits suspects
        return {acc: RiskScore(account_id=acc, score=73.0, level="high", reasons=["…"], components={}) for acc in features}
```
Puis dans `.env` : `RISK_SCORER=mon_module:MonModele`.
Le module doit être importable : le placer dans `backend/`, ou lancer avec `PYTHONPATH=..` pour importer depuis le dossier `ai/` du dépôt
(ex. `RISK_SCORER=ai.scorer:MonModele`).
`known_fraud` fournit le label pour l'entraînement : ne pas évaluer sur les comptes d'entraînement.
Aucun changement d'API n'est nécessaire : `/analysis/risk`, `/graph`, `/accounts/{id}` et `/analysis/hubs` utilisent le nouveau scorer.

Le scorer par défaut est une heuristique explicable : 25 % connectivité (hub) + 25 % compte de transit (entrées ≈ sorties)
+ 35 % participation à des circuits à montants quasi identiques + 15 % centralité PageRank.

## Algorithmes en bref

- **Hubs** : nombre de contreparties distinctes (entrantes + sortantes). `collector` si ≥ 75 % entrantes, `distributor` si ≤ 25 %, sinon `relay`.
- **Circuits** : circuits simples de longueur 3 à 8 dans chaque composante fortement connexe (`networkx.simple_cycles` avec borne de longueur).
  `uniformity = min/max` des montants cumulés des maillons. Recherche bornée à 50 000 circuits (`scan_capped` le signale).
- **Simulation de blocage** : on retire les comptes du réseau étudié et on compare avant/après : composantes, plus grande composante, circuits, flux, arêtes.
  Verdict `collapsed` si la plus grande composante diminue d'au moins `collapse_threshold` (50 % par défaut).
- **Démantèlement glouton** : retire `k` comptes un par un (plus haut degré / intermédiarité / risque) et renvoie la courbe de fragmentation.

## Tests

```bash
pytest -q
```
Les tests tournent sur le dépôt en mémoire avec le jeu synthétique (hubs, circuits, risque, simulation, endpoints, ingestion).
**Le dépôt Neo4j n'est pas couvert par les tests automatiques** : à vérifier sur une vraie base
(`GRAPH_BACKEND=neo4j`, `POST /api/data/synthetic`, puis comparer `/api/stats` et `/api/analysis/hubs` avec le mode mémoire).

## Limites connues

- Les analyses (circuits, risque, simulation) travaillent sur un graphe en mémoire (`MAX_GRAPH_EDGES`). Sur PaySim complet, charger un sous-ensemble.
- Les circuits ignorent l'ordre temporel des transactions (seuls les montants agrégés comptent).
- Le blocage `persist` / `POST /accounts/{id}/block` retire le compte des analyses mais ne supprime pas ses transactions.
- Pas d'authentification.
