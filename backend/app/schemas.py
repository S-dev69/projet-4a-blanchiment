"""Schémas de l'API (documentés dans /docs et docs/openapi.json)."""
from typing import Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["low", "medium", "high"]
Verdict = Literal["collapsed", "partial", "resilient"]
Scope = Literal["component", "ego", "fraud"]
Pattern = Literal["collector", "distributor", "relay"]


class Stats(BaseModel):
    accounts: int = Field(description="Nombre de comptes (sommets)")
    transactions: int = Field(description="Nombre de transactions chargées")
    fraud_accounts: int = Field(description="Comptes liés à au moins une transaction étiquetée frauduleuse")
    blocked_accounts: int = Field(description="Comptes actuellement bloqués")


class HealthOut(BaseModel):
    status: Literal["ok", "degraded"]
    backend: str = Field(description="memory ou neo4j")
    database_reachable: bool


class RiskOut(BaseModel):
    account_id: str
    score: float = Field(description="Score de risque de 0 à 100")
    level: RiskLevel
    reasons: list[str] = Field(description="Explications lisibles (à afficher à l'utilisateur)")
    components: dict[str, float] = Field(description="Détail du score par critère (0..1)")


class HubOut(BaseModel):
    account_id: str
    in_degree: int = Field(description="Nb de comptes distincts qui lui envoient de l'argent")
    out_degree: int = Field(description="Nb de comptes distincts auxquels il envoie de l'argent")
    degree: int
    in_tx: int
    out_tx: int
    in_amount: float
    out_amount: float
    blocked: bool
    pattern: Pattern = Field(description="collector = collecte, distributor = redistribue, relay = les deux")
    risk_score: float | None = Field(description="Score de risque 0..100 (null si compte bloqué)")


class CycleOut(BaseModel):
    accounts: list[str] = Field(description="Comptes du circuit dans l'ordre : a0 -> a1 -> ... -> a0")
    length: int
    total_amount: float = Field(description="Somme des montants cumulés sur les maillons du circuit")
    bottleneck_amount: float = Field(description="Montant cumulé du maillon le plus faible")
    uniformity: float = Field(description="min/max des montants des maillons ; proche de 1 = l'argent tourne à l'identique")
    tx_count: int
    has_fraud_label: bool


class CyclesResponse(BaseModel):
    count: int
    cycles: list[CycleOut]
    scan_capped: bool = Field(description="true si la recherche a été interrompue (trop de circuits) : résultats partiels")


class Counterparty(BaseModel):
    account_id: str
    direction: Literal["in", "out"] = Field(description="in = il reçoit de ce compte, out = il envoie à ce compte")
    tx_count: int
    total_amount: float


class AccountDetail(BaseModel):
    account_id: str
    blocked: bool
    known_fraud: bool
    in_degree: int
    out_degree: int
    in_amount: float
    out_amount: float
    risk: RiskOut | None = Field(description="null si le compte est bloqué")
    counterparties: list[Counterparty] = Field(description="20 principales contreparties par montant")


class BlockResult(BaseModel):
    account_id: str
    blocked: bool


class GraphNode(BaseModel):
    id: str
    degree: int
    risk_score: float | None
    risk_level: RiskLevel | None
    known_fraud: bool
    blocked: bool
    in_cycle: bool = Field(description="true si le compte est dans un circuit suspect")


class GraphEdge(BaseModel):
    source: str
    target: str
    tx_count: int
    total_amount: float
    fraud: bool


class GraphOut(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    truncated: bool = Field(description="true si le sous-graphe a été tronqué à `limit` nœuds")


class BlockRequest(BaseModel):
    account_ids: list[str] = Field(min_length=1, max_length=20, description="Comptes à bloquer (simulation)")
    scope: Scope = Field("component", description="Réseau étudié : component | ego | fraud")
    radius: int = Field(2, ge=1, le=6, description="Rayon en sauts (scope=ego uniquement)")
    max_cycle_len: int = Field(6, ge=3, le=8)
    collapse_threshold: float = Field(0.5, gt=0, le=1, description="Réduction de la plus grande composante à partir de laquelle on parle d'effondrement")
    persist: bool = Field(False, description="true = bloquer réellement les comptes en base après la simulation")


class NetworkMetrics(BaseModel):
    nodes: int
    edges: int
    components: int = Field(description="Nombre de composantes connexes")
    largest_component: int = Field(description="Taille (en comptes) de la plus grande composante")
    cycles: int
    cycles_capped: bool
    total_flow: float
    fraud_accounts: int


class Reductions(BaseModel):
    largest_component: float | None = Field(description="1 - après/avant ; 1 = totalement éclaté. null si non calculable")
    edges: float | None
    cycles: float | None
    total_flow: float | None


class BlockResponse(BaseModel):
    targets: list[str]
    targets_in_network: list[str]
    scope: Scope
    before: NetworkMetrics
    after: NetworkMetrics
    reductions: Reductions
    verdict: Verdict
    collapsed: bool
    top_components_after: list[int] = Field(description="Tailles des 5 plus grandes composantes restantes")
    persisted: bool


class DismantleRequest(BaseModel):
    k: int = Field(5, ge=1, le=50, description="Nombre de comptes à retirer")
    strategy: Literal["degree", "betweenness", "risk"] = "degree"
    seed_account: str | None = Field(None, description="Compte dont on étudie la composante (défaut : la plus grande composante)")
    collapse_threshold: float = Field(0.5, gt=0, le=1)


class DismantleStep(BaseModel):
    step: int
    removed: str
    largest_component: int
    components: int
    nodes_remaining: int


class DismantleResponse(BaseModel):
    strategy: str
    initial_nodes: int
    initial_largest_component: int
    final_largest_component: int
    reduction: float | None
    verdict: Verdict
    steps: list[DismantleStep]


class IngestResponse(BaseModel):
    transactions_loaded: int
    stats: Stats


class LoadRequest(BaseModel):
    filename: str = Field(description="Nom de fichier dans le dossier DATA_DIR du serveur")
    format: Literal["paysim", "generic"] = "paysim"
    limit: int | None = Field(None, ge=1, description="Ne charger que les N premières transactions")
    tx_types: list[str] | None = Field(None, description="PaySim : filtrer sur ces types (ex : TRANSFER, CASH_OUT)")
    reset: bool = Field(True, description="Vider la base avant de charger")


class SyntheticRequest(BaseModel):
    seed: int = 42
    reset: bool = True
