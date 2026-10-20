# API backend — guide pour le frontend

Ce document suffit pour consommer le backend **sans lire son code**.
Documentation interactive (tester les appels dans le navigateur) : **http://localhost:8000/docs**
Contrat machine : [`openapi.json`](openapi.json) (voir « Générer les types TypeScript » en bas).

- **URL de base** : `http://localhost:8000/api`
- **Format** : JSON partout. CORS autorisé pour `http://localhost:5173` (Vite) et `http://localhost:3000` (configurable côté backend, variable `CORS_ORIGINS`).
- **Erreurs** : `{"detail": "message lisible"}` avec les codes `404` (compte/fichier inconnu), `409` (graphe vide), `422` (paramètre ou CSV invalide). Pour un `422` de validation de paramètre, `detail` est une liste d'erreurs (format FastAPI standard).
- **Aucune authentification** (projet pédagogique).

## Vocabulaire

| Terme | Signification |
|---|---|
| **compte** | sommet du graphe, identifié par une chaîne (`"C900000"`) |
| **lien / arête** `source → target` | tous les virements d'un compte vers un autre, **agrégés** (`tx_count` virements, `total_amount` cumulé) |
| **hub** | compte avec beaucoup de contreparties distinctes. `pattern` : `collector` (reçoit de beaucoup), `distributor` (envoie à beaucoup), `relay` (les deux) |
| **circuit** | boucle `A → B → C → A`. `uniformity` proche de 1 = l'argent tourne presque à l'identique (très suspect) |
| **score de risque** | nombre de 0 à 100 + `level` : `low` (< 35), `medium` (35 – 60), `high` (≥ 60) + `reasons` (phrases à afficher telles quelles) |
| `known_fraud` | le compte est lié à une transaction **étiquetée frauduleuse dans le jeu de données** (vérité terrain, pas une prédiction) |
| `blocked` | compte bloqué : **disparaît** de toutes les analyses (hubs, circuits, risque, graphe) tant qu'il n'est pas débloqué |

## Parcours type d'une interface

| Écran | Appels |
|---|---|
| Accueil / chargement des données | `POST /data/synthetic` (démo) ou `POST /data/upload`, puis `GET /stats` |
| Tableau de bord | `GET /stats`, `GET /analysis/risk?limit=10`, `GET /analysis/hubs?limit=10` |
| Vue graphe | `GET /graph` (comptes à risque) puis `GET /graph?center=<id>&radius=2` au clic sur un nœud |
| Fiche d'un compte | `GET /accounts/{id}` |
| Circuits | `GET /analysis/cycles?min_uniformity=0.8` |
| Simulation de blocage | `POST /simulation/block` (résultat avant/après) puis, si l'utilisateur confirme, `POST /accounts/{id}/block` |

Suggestion d'affichage : couleur du nœud selon `risk_level` (vert/orange/rouge), contour spécial si `known_fraud`, icône si `in_cycle`, nœud grisé si `blocked`, épaisseur de l'arête ∝ `total_amount`, arête rouge si `fraud`.

---

## Système

### `GET /health`
```json
{ "status": "ok", "backend": "memory", "database_reachable": true }
```
`status` vaut `"degraded"` si Neo4j est injoignable. `backend` : `memory` ou `neo4j`.

### `GET /stats`
```json
{ "accounts": 273, "transactions": 1330, "fraud_accounts": 22, "blocked_accounts": 0 }
```

---

## Données

Toutes ces routes **remplacent** les données existantes par défaut (`reset=true`).

### `POST /data/synthetic` — jeu de démonstration
Corps optionnel : `{"seed": 42, "reset": true}`. Charge un petit jeu avec un réseau frauduleux caché (idéal pour développer le frontend sans télécharger de dataset).

Réponse (identique pour les 3 routes de chargement) :
```json
{ "transactions_loaded": 1330,
  "stats": { "accounts": 273, "transactions": 1330, "fraud_accounts": 22, "blocked_accounts": 0 } }
```

### `POST /data/upload?format=generic|paysim&reset=true&limit=…` — envoyer un CSV
`multipart/form-data`, champ `file`. Pour les petits fichiers (le fichier est lu en mémoire).
```ts
const form = new FormData();
form.append("file", file);
await fetch(`${API}/data/upload?format=paysim&limit=100000`, { method: "POST", body: form });
```
Formats CSV :
- `paysim` : colonnes PaySim d'origine (`step,type,amount,nameOrig,…,nameDest,…,isFraud`).
- `generic` (défaut) : `src,dst` obligatoires ; optionnelles `amount` (défaut 1), `tx_id`, `step`, `type`, `is_fraud` (0/1).
CSV invalide → `422` avec la liste des colonnes manquantes, **les données existantes sont conservées**.

### `POST /data/load` — fichier déjà présent sur le serveur
Pour les gros fichiers (dossier `data/` du backend) :
`{"filename": "paysim.csv", "format": "paysim", "limit": 500000, "tx_types": ["TRANSFER","CASH_OUT"], "reset": true}`

### `POST /data/refresh` → `204`
Invalide le cache si la base Neo4j a été modifiée en dehors de l'API.

---

## Analyse

### `GET /analysis/hubs`
| Paramètre | Défaut | Rôle |
|---|---|---|
| `limit` | 20 | nombre de hubs (max 200) |
| `min_degree` | 2 | contreparties distinctes minimum (entrantes + sortantes) |
| `include_blocked` | false | inclure les comptes bloqués |

```json
[{ "account_id": "M100000", "in_degree": 60, "out_degree": 0, "degree": 60,
   "in_tx": 60, "out_tx": 0, "in_amount": 2569.41, "out_amount": 0.0,
   "blocked": false, "pattern": "collector", "risk_score": 34.8 }]
```
⚠ Un hub n'est pas forcément frauduleux (ici : un commerçant légitime). Croiser avec `risk_score`.

### `GET /analysis/cycles`
| Paramètre | Défaut | Rôle |
|---|---|---|
| `min_len` / `max_len` | 3 / 6 | longueur des circuits (max 8) |
| `min_amount` | 0 | ignorer les liens dont le montant cumulé est inférieur |
| `min_uniformity` | 0 | `0.8` recommandé : ne garder que les circuits aux montants quasi constants |
| `limit` | 50 | nombre de circuits, triés par montant du maillon le plus faible |

```json
{ "count": 1,
  "cycles": [{ "accounts": ["C900000","C910001","C910002","C910003"], "length": 4,
               "total_amount": 430566.55, "bottleneck_amount": 104401.95, "uniformity": 0.9412,
               "tx_count": 12, "has_fraud_label": true }],
  "scan_capped": false }
```
`accounts` : ordre du circuit, le dernier renvoie au premier. Si `scan_capped` est `true`, la recherche a été interrompue (trop de circuits) : prévenir l'utilisateur que la liste est partielle et lui proposer d'augmenter `min_uniformity` / `min_amount`.

### `GET /analysis/risk`
`limit` (20), `level` (`low|medium|high`, optionnel). Comptes triés par score décroissant.
```json
[{ "account_id": "C900000", "score": 65.8, "level": "high",
   "reasons": ["Hub : 18 contreparties distinctes",
               "Participe à 2 circuit(s) à montants quasi identiques",
               "Forte centralité dans le réseau"],
   "components": { "connectivity": 0.7163, "pass_through": 0.3836, "cycles": 0.6667, "centrality": 1.0 } }]
```
`components` (0 à 1) permet d'afficher un radar/barres de détail.

### `GET /graph` — sous-graphe à dessiner
| Paramètre | Défaut | Rôle |
|---|---|---|
| `center` | — | compte central. **Absent** : les comptes les plus à risque |
| `radius` | 2 | rayon en sauts autour de `center` (sens des arêtes ignoré) |
| `limit` | 200 | nombre max de nœuds (max 2000) |

```json
{ "nodes": [{ "id": "C900000", "degree": 18, "risk_score": 65.8, "risk_level": "high",
              "known_fraud": true, "blocked": false, "in_cycle": true }],
  "edges": [{ "source": "C900000", "target": "C910001", "tx_count": 3,
              "total_amount": 110925.25, "fraud": true }],
  "truncated": false }
```
Toutes les arêtes renvoyées ont leurs deux extrémités dans `nodes`. `truncated: true` → afficher « graphe partiel ». `404` si `center` est inconnu ou bloqué.

---

## Comptes

### `GET /accounts/{account_id}`
```json
{ "account_id": "C900000", "blocked": false, "known_fraud": true,
  "in_degree": 14, "out_degree": 4, "in_amount": 555422.7, "out_amount": 213072.14,
  "risk": { "account_id": "C900000", "score": 65.8, "level": "high", "reasons": ["…"], "components": {"…": 0} },
  "counterparties": [{ "account_id": "C910001", "direction": "out", "tx_count": 3, "total_amount": 110925.25 }] }
```
`direction` : `out` = ce compte envoie à `account_id`, `in` = il reçoit de lui. 20 contreparties max, triées par montant. `risk` est `null` si le compte est bloqué. `404` si inconnu.

### `POST /accounts/{account_id}/block` · `POST /accounts/{account_id}/unblock`
Blocage **persistant**. Réponse : `{"account_id": "C900000", "blocked": true}`. `404` si inconnu.
Après un blocage, ré-interroger `/graph`, `/analysis/*` : le compte en a disparu.

---

## Simulation : « si on bloque ce compte, le réseau s'effondre-t-il ? »

### `POST /simulation/block`
Corps :
```json
{ "account_ids": ["C900000"], "scope": "component", "radius": 2,
  "max_cycle_len": 6, "collapse_threshold": 0.5, "persist": false }
```
| Champ | Défaut | Rôle |
|---|---|---|
| `account_ids` | — | 1 à 20 comptes à bloquer (obligatoire) |
| `scope` | `component` | réseau étudié : `component` = tous les comptes reliés aux comptes bloqués ; `ego` = ceux à ≤ `radius` sauts ; `fraud` = uniquement les comptes `known_fraud` |
| `collapse_threshold` | 0.5 | baisse de la taille de la plus grande composante à partir de laquelle on parle d'effondrement |
| `persist` | false | `true` = bloque réellement les comptes (après la simulation) |

La simulation **ne modifie rien** tant que `persist` vaut `false`.

Réponse :
```json
{ "targets": ["C900000"], "targets_in_network": ["C900000"], "scope": "component",
  "before": { "nodes": 22, "edges": 23, "components": 1, "largest_component": 22,
              "cycles": 2, "cycles_capped": false, "total_flow": 1179754.03, "fraud_accounts": 22 },
  "after":  { "nodes": 21, "edges": 5,  "components": 16, "largest_component": 4,
              "cycles": 0, "cycles_capped": false, "total_flow": 411259.19, "fraud_accounts": 21 },
  "reductions": { "largest_component": 0.8182, "edges": 0.7826, "cycles": 1.0, "total_flow": 0.6514 },
  "verdict": "collapsed", "collapsed": true,
  "top_components_after": [4, 3, 1, 1, 1], "persisted": false }
```
- `verdict` : `collapsed` (réduction ≥ seuil), `partial` (≥ seuil/2), `resilient` (le réseau tient).
- `reductions.*` : `1 - après/avant` (0 = rien changé, 1 = tout disparu) ; `null` si « avant » vaut 0.
- `top_components_after` : tailles des 5 plus grands morceaux restants (pour un histogramme « avant/après »).
- `404` si un compte est inconnu ou déjà bloqué.

### `POST /simulation/dismantle` — démantèlement glouton
Retire un à un les `k` comptes les plus critiques et suit la fragmentation (courbe « effondrement »).
```json
{ "k": 5, "strategy": "degree", "seed_account": "C900000", "collapse_threshold": 0.5 }
```
`strategy` : `degree` (plus connecté), `betweenness` (plus d'intermédiaire, approximé), `risk` (meilleur score de risque). `seed_account` optionnel : sinon on travaille sur la plus grande composante.
```json
{ "strategy": "degree", "initial_nodes": 22, "initial_largest_component": 22,
  "final_largest_component": 3, "reduction": 0.8636, "verdict": "collapsed",
  "steps": [{ "step": 1, "removed": "C900000", "largest_component": 4, "components": 16, "nodes_remaining": 21 }] }
```
Aucune modification en base. Tracer `steps[].largest_component` en fonction de `step` donne la courbe de démantèlement.

---

## Générer les types TypeScript
```bash
npx openapi-typescript backend/docs/openapi.json -o src/api/types.ts
```
(le fichier est régénéré par `python -m scripts.export_openapi` quand l'API change.)
