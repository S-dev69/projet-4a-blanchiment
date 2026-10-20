"""Dépôt Neo4j.

Modèle : (:Account {id, blocked, fraud})-[:TRANSFER {tx_id, amount, step, type, is_fraud}]->(:Account)
"""
from typing import Iterable

import networkx as nx
from neo4j import GraphDatabase

from app.domain import Transaction
from app.repositories.base import GraphRepository

_INSERT = """
UNWIND $rows AS r
MERGE (a:Account {id: r.src}) ON CREATE SET a.blocked = false, a.fraud = false
MERGE (b:Account {id: r.dst}) ON CREATE SET b.blocked = false, b.fraud = false
CREATE (a)-[:TRANSFER {tx_id: r.tx_id, amount: r.amount, step: r.step, type: r.type, is_fraud: r.is_fraud}]->(b)
"""

_FINALIZE = """
MATCH (a:Account)-[t:TRANSFER]-()
WHERE t.is_fraud = true
WITH DISTINCT a
SET a.fraud = true
"""

_LOAD_GRAPH = """
MATCH (a:Account)-[t:TRANSFER]->(b:Account)
WITH a, b, count(t) AS cnt, sum(t.amount) AS total, max(t.amount) AS max_amount,
     max(CASE WHEN t.is_fraud THEN 1 ELSE 0 END) AS fraud
ORDER BY total DESC
LIMIT $limit
RETURN a.id AS src, coalesce(a.blocked, false) AS src_blocked, coalesce(a.fraud, false) AS src_fraud,
       b.id AS dst, coalesce(b.blocked, false) AS dst_blocked, coalesce(b.fraud, false) AS dst_fraud,
       cnt, total, max_amount, fraud
"""

_TOP_DEGREE = """
MATCH (a:Account)
WHERE $include_blocked OR coalesce(a.blocked, false) = false
OPTIONAL MATCH (a)<-[i:TRANSFER]-(s:Account)
WITH a, count(DISTINCT s) AS in_degree, count(i) AS in_tx, coalesce(sum(i.amount), 0.0) AS in_amount
OPTIONAL MATCH (a)-[o:TRANSFER]->(d:Account)
WITH a, in_degree, in_tx, in_amount,
     count(DISTINCT d) AS out_degree, count(o) AS out_tx, coalesce(sum(o.amount), 0.0) AS out_amount
WITH a, in_degree, out_degree, in_degree + out_degree AS degree, in_tx, out_tx, in_amount, out_amount
WHERE degree >= $min_degree
RETURN a.id AS account_id, in_degree, out_degree, degree, in_tx, out_tx, in_amount, out_amount,
       coalesce(a.blocked, false) AS blocked
ORDER BY degree DESC, account_id ASC
LIMIT $limit
"""


class Neo4jGraphRepository(GraphRepository):
    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j") -> None:
        super().__init__()
        self._driver = GraphDatabase.driver(uri, auth=(user, password))
        self._database = database
        self._schema_ready = False

    # -- helpers -----------------------------------------------------------
    def _query(self, query: str, **params) -> list[dict]:
        records, _, _ = self._driver.execute_query(query, params, database_=self._database)
        return [r.data() for r in records]

    def _autocommit(self, query: str, **params) -> None:
        """Requêtes qui ne tolèrent pas une transaction managée (ex : IN TRANSACTIONS)."""
        with self._driver.session(database=self._database) as session:
            session.run(query, **params).consume()

    def _ensure_schema(self) -> None:
        if not self._schema_ready:
            self._query("CREATE CONSTRAINT account_id IF NOT EXISTS FOR (a:Account) REQUIRE a.id IS UNIQUE")
            self._schema_ready = True

    # -- GraphRepository ---------------------------------------------------
    def ping(self) -> bool:
        try:
            self._driver.verify_connectivity()
            return True
        except Exception:
            return False

    def clear(self) -> None:
        self._autocommit("MATCH (n) CALL { WITH n DETACH DELETE n } IN TRANSACTIONS OF 10000 ROWS")
        self._ensure_schema()
        self.bump()

    def insert_transactions(self, txs: Iterable[Transaction]) -> int:
        self._ensure_schema()
        rows = [
            {
                "tx_id": t.tx_id,
                "src": t.src,
                "dst": t.dst,
                "amount": t.amount,
                "step": t.step,
                "type": t.tx_type,
                "is_fraud": t.is_fraud,
            }
            for t in txs
        ]
        if rows:
            self._query(_INSERT, rows=rows)
        self.bump()
        return len(rows)

    def finalize_ingestion(self) -> None:
        self._query(_FINALIZE)
        self.bump()

    def load_graph(self, max_edges: int | None = None) -> nx.DiGraph:
        rows = self._query(_LOAD_GRAPH, limit=max_edges or 10**9)
        G = nx.DiGraph()
        for r in rows:
            G.add_node(r["src"], blocked=r["src_blocked"], fraud=r["src_fraud"])
            G.add_node(r["dst"], blocked=r["dst_blocked"], fraud=r["dst_fraud"])
            G.add_edge(
                r["src"],
                r["dst"],
                count=int(r["cnt"]),
                total=float(r["total"]),
                max_amount=float(r["max_amount"]),
                fraud=bool(r["fraud"]),
            )
        return G

    def top_degree(self, limit: int, min_degree: int, include_blocked: bool) -> list[dict]:
        return self._query(_TOP_DEGREE, limit=limit, min_degree=min_degree, include_blocked=include_blocked)

    def set_blocked(self, account_id: str, blocked: bool) -> bool:
        rows = self._query("MATCH (a:Account {id: $id}) SET a.blocked = $b RETURN a.id AS id", id=account_id, b=blocked)
        self.bump()
        return bool(rows)

    def stats(self) -> dict:
        acc = self._query(
            "MATCH (a:Account) RETURN count(a) AS accounts, "
            "count(CASE WHEN a.fraud = true THEN 1 END) AS fraud_accounts, "
            "count(CASE WHEN a.blocked = true THEN 1 END) AS blocked_accounts"
        )[0]
        tx = self._query("MATCH ()-[t:TRANSFER]->() RETURN count(t) AS transactions")[0]
        return {**acc, **tx}

    def close(self) -> None:
        self._driver.close()
