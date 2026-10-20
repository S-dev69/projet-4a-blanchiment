"""Dépôt en mémoire (networkx) : permet de développer/tester sans Neo4j."""
from typing import Iterable

import networkx as nx

from app.domain import Transaction
from app.repositories.base import GraphRepository, limit_heaviest_edges


class MemoryGraphRepository(GraphRepository):
    def __init__(self) -> None:
        super().__init__()
        self._g = nx.DiGraph()
        self._tx_count = 0

    def ping(self) -> bool:
        return True

    def clear(self) -> None:
        self._g = nx.DiGraph()
        self._tx_count = 0
        self.bump()

    def insert_transactions(self, txs: Iterable[Transaction]) -> int:
        n = 0
        g = self._g
        for t in txs:
            for acc in (t.src, t.dst):
                if acc not in g:
                    g.add_node(acc, blocked=False, fraud=False)
            if g.has_edge(t.src, t.dst):
                e = g[t.src][t.dst]
                e["count"] += 1
                e["total"] += t.amount
                e["max_amount"] = max(e["max_amount"], t.amount)
                e["fraud"] = e["fraud"] or t.is_fraud
            else:
                g.add_edge(t.src, t.dst, count=1, total=t.amount, max_amount=t.amount, fraud=t.is_fraud)
            if t.is_fraud:
                g.nodes[t.src]["fraud"] = True
                g.nodes[t.dst]["fraud"] = True
            n += 1
        self._tx_count += n
        self.bump()
        return n

    def finalize_ingestion(self) -> None:
        self.bump()

    def load_graph(self, max_edges: int | None = None) -> nx.DiGraph:
        return limit_heaviest_edges(self._g.copy(), max_edges)

    def top_degree(self, limit: int, min_degree: int, include_blocked: bool) -> list[dict]:
        g = self._g
        rows = []
        for n, d in g.nodes(data=True):
            if d.get("blocked") and not include_blocked:
                continue
            in_deg, out_deg = g.in_degree(n), g.out_degree(n)
            degree = in_deg + out_deg
            if degree < min_degree:
                continue
            rows.append(
                {
                    "account_id": n,
                    "in_degree": in_deg,
                    "out_degree": out_deg,
                    "degree": degree,
                    "in_tx": g.in_degree(n, weight="count"),
                    "out_tx": g.out_degree(n, weight="count"),
                    "in_amount": float(g.in_degree(n, weight="total")),
                    "out_amount": float(g.out_degree(n, weight="total")),
                    "blocked": bool(d.get("blocked")),
                }
            )
        rows.sort(key=lambda r: (-r["degree"], r["account_id"]))
        return rows[:limit]

    def set_blocked(self, account_id: str, blocked: bool) -> bool:
        if account_id not in self._g:
            return False
        self._g.nodes[account_id]["blocked"] = blocked
        self.bump()
        return True

    def stats(self) -> dict:
        nodes = self._g.nodes(data=True)
        return {
            "accounts": self._g.number_of_nodes(),
            "transactions": self._tx_count,
            "fraud_accounts": sum(1 for _, d in nodes if d.get("fraud")),
            "blocked_accounts": sum(1 for _, d in nodes if d.get("blocked")),
        }
