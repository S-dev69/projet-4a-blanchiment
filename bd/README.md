# Base de données graphe

## Recréer la base

Avec Docker, `docker compose up -d --build` à la racine du projet suffit : le service `bd-init` charge et analyse les
données au premier démarrage. `installer.py` sert pour le jeu complet ou pour travailler sans Docker.

| Besoin | Commande (depuis `bd/`) |
|---|---|
| Recharger la base avec Docker | `docker compose run --rm bd-init python scripts/initialiser.py --reset` |
| Tout installer sur le PC, ou tout remettre à zéro | `python installer.py` |
| Charger tout le jeu IBM au lieu de l'extrait | `python installer.py --complet` |
| Installer sans Docker | `python installer.py --sans-docker` |
| Arrêter / redémarrer Neo4j | `docker compose stop neo4j` / `docker compose start neo4j` |
| Supprimer la base et ses données | `docker compose down -v` |

Pour les commandes suivantes, activer d'abord l'environnement créé par l'installation :
`.venv\Scripts\activate` (Windows) ou `source .venv/bin/activate` (macOS, Linux).

| Besoin | Commande |
|---|---|
| Relancer la détection après un changement de `parametres.json` | `python scripts/analyser.py` puis `python scripts/robustesse.py` |
| Contrôler la base | `python scripts/verifier.py` |
| Mesurer la qualité de la détection | `python scripts/evaluer.py` |
| Refabriquer les fichiers de `donnees/` depuis Kaggle | `python scripts/preparer_donnees.py` |

**Sans Docker** : créer une base Neo4j **5.26** vide (Neo4j Desktop par exemple), reporter son mot de passe dans
le `.env` de la racine, lancer `python installer.py --sans-docker` une première fois pour télécharger les plugins, copier les
deux `.jar` de `bd/plugins` dans le dossier `plugins` de Neo4j, ajouter
`dbms.security.procedures.unrestricted=gds.*,apoc.*` à `neo4j.conf`, redémarrer Neo4j, puis relancer la commande.

**Avec `--complet`** : 422 726 comptes et 4,5 millions de virements. Le script télécharge environ 500 Mo depuis Kaggle
(sans compte). Compter une quinzaine de minutes et environ 6 Go de mémoire pour Docker. Mettre d'abord `NEO4J_HEAP=3G` et
`NEO4J_PAGECACHE=1G` dans le `.env` de la racine.

## Données

[IBM Transactions for Anti Money Laundering](https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml),
version HI-Small, septembre 2022. Données sous licence
[CDLA-Sharing-1.0](https://cdla.dev/sharing-1-0/), présentées dans [cet article](https://arxiv.org/abs/2306.16424).

Pourquoi ce jeu : ce sont des virements entre comptes, avec chaque virement frauduleux étiqueté et le nom des schémas
utilisés. Elliptic, l'autre piste, décrit des transactions Bitcoin anonymisées et non des comptes.
**Ces données sont simulées par IBM** : aucune banque ne publie ses vrais virements.

`donnees/` contient un extrait : les 6 357 comptes qui touchent à une fraude, tous leurs partenaires, et tous les
virements entre eux. Les fraudes y sont donc bien plus fréquentes que dans le jeu complet. Conversions faites par
`preparer_donnees.py` : virements vers soi-même ignorés, montants en euros au taux du jeu, pays déduit de la banque.
La date d'ouverture des comptes n'existe pas dans ce jeu.

## Modèle

```
(:Compte)-[:TRANSACTION]->(:Compte)       tous les virements
(:Compte)-[:LIEN_PONCTUEL]->(:Compte)     calculé : virements entre comptes qui n'échangent presque jamais
(:Alerte)-[:CONCERNE {ordre, role}]->(:Compte)
(:MesureRobustesse)                       un point des courbes de robustesse
```

| Élément | Données de départ | Calculé par l'analyse |
|---|---|---|
| `Compte` | `id`, `nom`, `type`, `banque`, `pays`, `date_ouverture` (vide ici), `recherche` | `score_risque`, `niveau_risque`, `facteurs_risque`, `communaute_id`, `composante_id`, `pagerank`, `intermediarite`, `intermediarite_suspecte`, `est_hub`, volumes, degrés, schémas repérés |
| `TRANSACTION` | `id`, `montant`, `devise`, `montant_eur`, `date`, `format` | |
| `LIEN_PONCTUEL` | | `montant_eur`, `nombre`, `date` |
| `Alerte` | | `id`, `type`, `gravite`, `statut`, `description` |

`verite_fraude` et `verite_schemas` contiennent la réponse connue. Seul `evaluer.py` les lit, jamais le score.

Contraintes d'unicité sur `Compte.id`, `TRANSACTION.id` et `Alerte.id`. Index sur `score_risque`,
`communaute_id`, `recherche`, `Alerte.statut` et `TRANSACTION.date`.

## Détection (`cypher/`, dans l'ordre)

L'idée centrale : une relation normale (salaire, fournisseur) se répète, alors que le blanchiment passe surtout par
des virements uniques. Les schémas sont donc cherchés dans les `LIEN_PONCTUEL`.

| Fichier | Rôle |
|---|---|
| `01` à `03` | schéma, puis chargement par lots sans doublon |
| `10_preparation` | efface les anciens résultats, calcule les volumes et les liens ponctuels |
| `11_algorithmes_gds` | PageRank, Betweenness, WCC, Louvain |
| `12_boucles` | boucles d'argent de toute longueur, avec les composantes fortement connexes (SCC) |
| `13_schemas` | dispersion, relais par des intermédiaires, chaînes de comptes de passage |
| `14_score_risque` | score sur 100 à partir des signaux |
| `15_reseau_suspect` | hubs qui tiennent le réseau de fraude |
| `16_robustesse_rangs` | ordres de suppression utilisés par `scripts/robustesse.py` |
| `90_requetes_demo` | requêtes à copier dans Neo4j Browser |

Tous les seuils et les poids sont dans `parametres.json`.

## Résultats

**Robustesse, sur le jeu complet** (422 726 comptes, 4 487 133 virements). Part des comptes restants encore reliés
dans le plus grand morceau, et stabilité des communautés entre parenthèses (1 = inchangées) :

| Comptes retirés | Hubs d'abord | Au hasard |
|---|---|---|
| 0 % | 88,0 % (1) | 88,0 % (1) |
| 1 % | 86,4 % (0,89) | 87,6 % (0,96) |
| 5 % | 82,2 % (0,82) | 86,0 % (0,91) |
| 10 % | 74,4 % (0,82) | 82,8 % (0,85) |
| 20 % | 59,1 % (0,82) | 76,5 % (0,79) |

Le réseau bancaire résiste plutôt bien. Viser les hubs l'abîme davantage que retirer des comptes au hasard, surtout à
partir de 10 %. L'ordre des hubs repose sur une intermédiarité estimée avec 1 000 comptes de départ.

**Attention à l'extrait** : retirer 0,1 % des comptes y fait tomber la part reliée de 97 % à environ 55 %. C'est un effet
de sa construction (il contient les clients de deux comptes géants), pas une propriété du réseau. Ne pas citer ce chiffre.

**Détection, au seuil de 50/100 :**

| | Extrait | Jeu complet |
|---|---|---|
| Comptes signalés | 1 209 | 1 267 |
| Dont liés à une fraude (précision) | 93 % | 89 % |
| Part des comptes liés à une fraude qui sont signalés (rappel) | 18 % | 18 % |

Les comptes signalés sont donc presque toujours les bons, mais beaucoup échappent aux règles. Cela dépend du schéma :
relais 92 %, dispersion 86 %, boucle 73 %, collecte puis dispersion 44 %, moins de 7 % pour les autres. La moitié des
comptes liés à une fraude n'appartiennent à aucun schéma connu : c'est là que le module IA peut apporter le plus.

Les seuils ont été choisis en regardant ce même jeu. Un essai des mêmes signaux principaux (hors base, en Python) sur
LI-Small, un autre jeu IBM où la fraude est plus rare, donne environ 60 % de précision et 8 % de rappel. C'est
l'estimation la plus prudente pour des données nouvelles.
