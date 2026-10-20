"""Score de risque par compte.

Interface pour le module IA : implémenter `RiskScorer.score(features) -> {account_id: RiskScore}`
puis pointer la variable d'environnement RISK_SCORER vers `module:Classe`.
Le scorer par défaut (HeuristicRiskScorer) est une heuristique explicable, sans apprentissage.
"""
import importlib
import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Protocol

import networkx as nx

from app.services.cycles import iter_cycle_stats


@dataclass
class AccountFeatures:
    account_id: str
    in_degree: int  # nb de contreparties distinctes émettrices
    out_degree: int  # nb de contreparties distinctes destinataires
    degree: int
    in_amount: float
    out_amount: float
    pass_through: float  # 0..1 : min(entrées, sorties) / max(entrées, sorties) — compte « de transit »
    pagerank: float
    suspicious_cycle_count: int  # circuits à montants quasi identiques passant par le compte
    known_fraud: bool  # label du jeu de données (à NE PAS utiliser pour entraîner puis évaluer)


@dataclass
class RiskScore:
    account_id: str
    score: float  # 0..100
    level: str  # low | medium | high
    reasons: list[str] = field(default_factory=list)
    components: dict[str, float] = field(default_factory=dict)


class RiskScorer(Protocol):
    def score(self, features: dict[str, AccountFeatures]) -> dict[str, RiskScore]: ...


def level_of(score: float) -> str:
    if score >= 60:
        return "high"
    if score >= 35:
        return "medium"
    return "low"


def extract_features(
    G: nx.DiGraph, max_cycle_len: int = 5, max_cycles: int = 5000, min_uniformity: float = 0.8
) -> dict[str, AccountFeatures]:
    if G.number_of_nodes() == 0:
        return {}
    pagerank = nx.pagerank(G, weight="total")
    cycle_count: Counter = Counter()
    for st in iter_cycle_stats(G, 3, max_cycle_len, min_uniformity=min_uniformity, scan_cap=max_cycles):
        for a in st["accounts"]:
            cycle_count[a] += 1
    feats = {}
    for n, d in G.nodes(data=True):
        in_amt = float(G.in_degree(n, weight="total"))
        out_amt = float(G.out_degree(n, weight="total"))
        hi, lo = max(in_amt, out_amt), min(in_amt, out_amt)
        feats[n] = AccountFeatures(
            account_id=n,
            in_degree=G.in_degree(n),
            out_degree=G.out_degree(n),
            degree=G.in_degree(n) + G.out_degree(n),
            in_amount=in_amt,
            out_amount=out_amt,
            pass_through=(lo / hi) if hi > 0 and lo > 0 else 0.0,
            pagerank=pagerank.get(n, 0.0),
            suspicious_cycle_count=cycle_count.get(n, 0),
            known_fraud=bool(d.get("fraud")),
        )
    return feats


def _ratio_to_max(values: dict[str, float]) -> dict[str, float]:
    peak = max(values.values(), default=0.0)
    return {k: (v / peak if peak > 0 else 0.0) for k, v in values.items()}


class HeuristicRiskScorer:
    """Combinaison pondérée : connectivité (hub), transit, circuits suspects, centralité."""

    WEIGHTS = {"connectivity": 0.25, "pass_through": 0.25, "cycles": 0.35, "centrality": 0.15}

    def score(self, features: dict[str, AccountFeatures]) -> dict[str, RiskScore]:
        conn = _ratio_to_max({k: math.log1p(f.degree) for k, f in features.items()})
        vol = _ratio_to_max({k: math.log1p(min(f.in_amount, f.out_amount)) for k, f in features.items()})
        cent = _ratio_to_max({k: f.pagerank for k, f in features.items()})
        out = {}
        for k, f in features.items():
            comps = {
                "connectivity": conn[k],
                "pass_through": f.pass_through * vol[k],
                "cycles": min(1.0, f.suspicious_cycle_count / 3),
                "centrality": cent[k],
            }
            score = round(100 * sum(self.WEIGHTS[c] * v for c, v in comps.items()), 1)
            reasons = []
            if comps["connectivity"] >= 0.6:
                reasons.append(f"Hub : {f.degree} contreparties distinctes")
            if f.suspicious_cycle_count:
                reasons.append(f"Participe à {f.suspicious_cycle_count} circuit(s) à montants quasi identiques")
            if f.pass_through >= 0.7 and vol[k] >= 0.3:
                reasons.append(f"Compte de transit : entrées ≈ sorties ({f.in_amount:.0f} / {f.out_amount:.0f})")
            if comps["centrality"] >= 0.6:
                reasons.append("Forte centralité dans le réseau")
            out[k] = RiskScore(
                account_id=k,
                score=score,
                level=level_of(score),
                reasons=reasons,
                components={c: round(v, 4) for c, v in comps.items()},
            )
        return out


def load_scorer(path: str) -> RiskScorer:
    """Charge un scorer depuis 'package.module:NomDeClasse'."""
    module_name, _, class_name = path.partition(":")
    if not module_name or not class_name:
        raise ValueError(f"RISK_SCORER invalide : {path!r} (attendu : 'module:Classe')")
    return getattr(importlib.import_module(module_name), class_name)()
