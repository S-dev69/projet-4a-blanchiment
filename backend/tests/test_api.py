from app.services.synthetic import MERCHANT_ID, MULE_ID


def test_health_and_stats(client):
    assert client.get("/api/health").json() == {"status": "ok", "backend": "memory", "database_reachable": True}
    s = client.get("/api/stats").json()
    assert s["accounts"] > 250 and s["fraud_accounts"] > 0


def test_hubs_endpoint(client):
    r = client.get("/api/analysis/hubs", params={"limit": 3})
    assert r.status_code == 200
    assert r.json()[0]["account_id"] == MERCHANT_ID


def test_cycles_endpoint(client):
    r = client.get("/api/analysis/cycles", params={"min_uniformity": 0.8, "limit": 10})
    body = r.json()
    assert r.status_code == 200 and body["count"] >= 2
    assert client.get("/api/analysis/cycles", params={"min_len": 5, "max_len": 3}).status_code == 422


def test_risk_endpoint(client):
    r = client.get("/api/analysis/risk", params={"limit": 5})
    assert MULE_ID in [x["account_id"] for x in r.json()]
    assert all(x["level"] == "high" for x in client.get("/api/analysis/risk", params={"level": "high"}).json())


def test_account_detail_and_404(client):
    r = client.get(f"/api/accounts/{MULE_ID}")
    body = r.json()
    assert r.status_code == 200 and body["known_fraud"] and body["risk"]["reasons"]
    assert client.get("/api/accounts/inconnu").status_code == 404


def test_graph_endpoint(client):
    g = client.get("/api/graph", params={"center": MULE_ID, "radius": 1}).json()
    ids = {n["id"] for n in g["nodes"]}
    assert MULE_ID in ids and "C910001" in ids
    assert all(e["source"] in ids and e["target"] in ids for e in g["edges"])
    assert client.get("/api/graph", params={"limit": 10}).json()["truncated"] is True
    assert client.get("/api/graph", params={"center": "x"}).status_code == 404


def test_simulation_endpoints(client):
    r = client.post("/api/simulation/block", json={"account_ids": [MULE_ID]})
    assert r.status_code == 200 and r.json()["collapsed"] is True
    assert client.post("/api/simulation/block", json={"account_ids": ["x"]}).status_code == 404
    assert client.post("/api/simulation/block", json={"account_ids": []}).status_code == 422
    d = client.post("/api/simulation/dismantle", json={"k": 2, "seed_account": MULE_ID})
    assert d.status_code == 200 and d.json()["steps"][0]["removed"] == MULE_ID


def test_block_persist_and_unblock(client):
    r = client.post("/api/simulation/block", json={"account_ids": [MULE_ID], "persist": True})
    assert r.json()["persisted"] is True
    assert client.get("/api/stats").json()["blocked_accounts"] == 1
    cycles = client.get("/api/analysis/cycles", params={"min_uniformity": 0.8}).json()
    assert not any(MULE_ID in c["accounts"] for c in cycles["cycles"])
    assert client.post(f"/api/accounts/{MULE_ID}/unblock").json() == {"account_id": MULE_ID, "blocked": False}
    assert client.get("/api/stats").json()["blocked_accounts"] == 0
    assert client.post("/api/accounts/inconnu/block").status_code == 404


def test_data_endpoints(client):
    r = client.post("/api/data/synthetic", json={"seed": 1})
    assert r.status_code == 200 and r.json()["transactions_loaded"] > 1000
    csv = "src,dst,amount,is_fraud\nA,B,10,0\nB,C,10,0\nC,A,10,1\n"
    r = client.post("/api/data/upload", files={"file": ("t.csv", csv, "text/csv")})
    assert r.json()["stats"]["accounts"] == 3
    bad = client.post("/api/data/upload", files={"file": ("t.csv", "x,y\n1,2\n", "text/csv")})
    assert bad.status_code == 422
    assert client.get("/api/stats").json()["accounts"] == 3  # l'upload invalide n'a pas vidé la base
    cyc = client.get("/api/analysis/cycles").json()
    assert cyc["count"] == 1 and cyc["cycles"][0]["accounts"] == ["A", "B", "C"]
    assert client.post("/api/data/load", json={"filename": "../etc/passwd"}).status_code == 404
