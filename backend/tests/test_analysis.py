import io

import pytest

from app.services.cycles import find_cycles
from app.services.hubs import get_hubs
from app.services.ingestion import ingest, iter_generic, iter_paysim
from app.services.simulation import greedy_dismantle, simulate_block
from app.services.synthetic import MERCHANT_ID, MULE_ID, RING_A, RING_B


def test_hubs_merchant_is_top_collector(ctx):
    hubs = get_hubs(ctx, 5, 2, False)
    assert hubs[0]["account_id"] == MERCHANT_ID
    assert hubs[0]["pattern"] == "collector"
    assert MULE_ID in {h["account_id"] for h in get_hubs(ctx, 10, 2, False)}


def test_cycles_find_both_rings(ctx):
    cycles, _ = find_cycles(ctx.active_graph(), 3, 6, min_uniformity=0.8)
    rings = [set(c["accounts"]) for c in cycles if MULE_ID in c["accounts"]]
    assert set(RING_A) in rings and set(RING_B) in rings
    assert all(c["has_fraud_label"] for c in cycles if MULE_ID in c["accounts"])


def test_risk_mule_above_merchant(ctx):
    risk = ctx.risk()
    assert risk[MULE_ID].score > risk[MERCHANT_ID].score
    top = sorted(risk.values(), key=lambda r: -r.score)[:5]
    assert MULE_ID in {r.account_id for r in top}
    assert risk[MULE_ID].level in {"medium", "high"}


def test_block_mule_collapses_network(ctx):
    res = simulate_block(ctx.active_graph(), [MULE_ID])
    assert res["collapsed"] and res["verdict"] == "collapsed"
    assert res["before"]["cycles"] >= 2 and res["after"]["cycles"] == 0
    assert res["reductions"]["largest_component"] >= 0.5


def test_block_merchant_is_resilient(ctx):
    res = simulate_block(ctx.active_graph(), [MERCHANT_ID])
    assert not res["collapsed"]


def test_simulation_does_not_mutate_graph(ctx):
    n = ctx.active_graph().number_of_nodes()
    simulate_block(ctx.active_graph(), [MULE_ID])
    assert ctx.active_graph().number_of_nodes() == n


def test_unknown_account_raises(ctx):
    with pytest.raises(KeyError):
        simulate_block(ctx.active_graph(), ["nope"])


@pytest.mark.parametrize("strategy", ["degree", "betweenness", "risk"])
def test_dismantle_from_mule_component(ctx, strategy):
    risk = {k: v.score for k, v in ctx.risk().items()}
    res = greedy_dismantle(ctx.active_graph(), 2, strategy, MULE_ID, risk)
    assert res["steps"][0]["removed"] == MULE_ID
    assert res["reduction"] >= 0.5


def test_blocked_account_leaves_active_graph(ctx):
    assert ctx.repo.set_blocked(MULE_ID, True)
    assert MULE_ID not in ctx.active_graph()
    cycles, _ = find_cycles(ctx.active_graph(), 3, 6, min_uniformity=0.8)
    assert not any(MULE_ID in c["accounts"] for c in cycles)


def test_ingest_paysim_and_generic():
    from app.repositories.memory import MemoryGraphRepository

    paysim = (
        "step,type,amount,nameOrig,oldbalanceOrg,newbalanceOrig,nameDest,oldbalanceDest,newbalanceDest,isFraud,isFlaggedFraud\n"
        "1,TRANSFER,100.5,A,0,0,B,0,0,1,0\n"
        "2,PAYMENT,20,B,0,0,C,0,0,0,0\n"
        "3,TRANSFER,5,C,0,0,C,0,0,0,0\n"
    )
    repo = MemoryGraphRepository()
    assert ingest(repo, iter_paysim(io.StringIO(paysim))) == 2  # l'auto-virement est ignoré
    assert repo.stats()["fraud_accounts"] == 2

    repo2 = MemoryGraphRepository()
    assert ingest(repo2, iter_generic(io.StringIO("src,dst\nA,B\nB,C\n"))) == 2

    with pytest.raises(ValueError):
        list(iter_paysim(io.StringIO("a,b\n1,2\n")))
