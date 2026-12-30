import pytest, lqms
from fastapi.testclient import TestClient
c = TestClient(lqms.app)
A = {"X-User": "a", "X-Role": "analyst"}; Q = {"X-User": "q", "X-Role": "qa"}

def post(kind, body, h=A): return c.post(f"/records/{kind}", headers=h, json=body)
def res(sid, v, **kw): return post("result", {"sample_id": sid, "test": "assay", "value": v, "low": 95, "high": 105, **kw})

@pytest.fixture(scope="module")
def sid(): return post("sample", {"code": "S1", "material": "m"}).json()["id"]

def test_validation_and_rbac(sid):
    assert post("sample", {"material": "m"}).status_code == 422
    assert post("capa", {"deviation_id": 1, "action": "a", "owner": "o"}).status_code == 403
    assert c.post("/records/result", headers={"X-User": "v", "X-Role": "viewer"}, json={}).status_code == 403

def test_oos_oot_and_blocking_controls(sid):
    for v in (100, 100.2, 99.9, 100.1, 99.8, 100.0): assert not res(sid, v).json()["oos"]
    assert res(sid, 103.9).json()["oot"] is True
    r = res(sid, 90).json(); assert r["oos"] and r["deviation_id"]
    eq = post("equipment", {"name": "H", "calibration_due": "2020-01-01"}, Q).json()["id"]
    assert res(sid, 100, equipment_id=eq).status_code == 409
    rg = post("reagent", {"name": "R", "lot": "1", "expiry": "2020-01-01"}, Q).json()["id"]
    assert res(sid, 100, reagent_id=rg).status_code == 409

def test_capa_workflow_and_signature(sid):
    d = res(sid, 80).json()["deviation_id"]
    cp = post("capa", {"deviation_id": d, "action": "a", "owner": "o"}, Q).json()["id"]
    assert c.post(f"/deviations/{d}/close", headers=Q).status_code == 409
    assert c.post(f"/capa/{cp}/close", headers=Q).json()["status"] == "done"
    assert c.post(f"/sign/{cp}", headers=Q, json={"meaning": "approved"}).status_code == 200
    assert c.get(f"/sign/{cp}/verify").json()[0]["valid_for_current_content"] is True
    lqms.db.execute("UPDATE records SET data=? WHERE id=?", ('{"deviation_id": 1, "action": "tampered", "owner": "o", "status": "done"}', cp))
    assert c.get(f"/sign/{cp}/verify").json()[0]["valid_for_current_content"] is False

def test_audit_chain_detects_tampering(sid):
    assert c.get("/audit/verify").json()["valid"] is True
    lqms.db.execute("DROP TRIGGER no_upd"); lqms.db.execute("UPDATE audit SET user='mallory' WHERE id=2")
    assert c.get("/audit/verify").json() == {"valid": False, "first_bad_id": 2}
    assert c.get("/metrics").json()["audit_events"] > 5
