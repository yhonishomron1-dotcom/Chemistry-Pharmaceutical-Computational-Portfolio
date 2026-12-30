"""Project 3 - Laboratory QMS demonstrator: FastAPI + SQLite, RBAC, OOS/OOT, CAPA, hash-chained audit trail.
Demonstration only: header-based identity, no authentication, not validated, not regulatory compliant."""
import os, json, hmac, hashlib, sqlite3, statistics
from datetime import date, datetime, timezone
from typing import Literal, Optional
from fastapi import FastAPI, HTTPException, Header, Body
from pydantic import BaseModel, Field, ValidationError

SIGN_KEY = os.getenv("LQMS_SIGN_KEY", "demo-key-not-secret").encode()
app = FastAPI(title="Lab QMS (demo)")
db = sqlite3.connect(os.getenv("LQMS_DB", ":memory:"), check_same_thread=False)
db.executescript("""
CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY, kind TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, at TEXT, user TEXT, action TEXT, record INT, data TEXT, prev TEXT, hash TEXT);
CREATE TRIGGER IF NOT EXISTS no_upd BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'append only'); END;
CREATE TRIGGER IF NOT EXISTS no_del BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'append only'); END;
""")

class Sample(BaseModel): code: str = Field(min_length=1); material: str; batch: str = ""
class Result(BaseModel):
    sample_id: int; test: str; value: float; low: float; high: float; unit: str = ""
    equipment_id: Optional[int] = None; reagent_id: Optional[int] = None
class Equipment(BaseModel): name: str; calibration_due: date
class Reagent(BaseModel): name: str; lot: str; expiry: date
class Deviation(BaseModel): title: str; severity: Literal["minor", "major", "critical"]; status: Literal["open", "closed"] = "open"
class CAPA(BaseModel): deviation_id: int; action: str; owner: str; status: Literal["open", "done"] = "open"
class Change(BaseModel): title: str; description: str; risk: Literal["low", "medium", "high"]; status: Literal["proposed", "approved", "implemented", "rejected"] = "proposed"
class Document(BaseModel): doc_id: str; title: str; version: str; status: Literal["draft", "effective", "obsolete"] = "draft"

MODELS = {"sample": Sample, "result": Result, "equipment": Equipment, "reagent": Reagent, "deviation": Deviation,
          "capa": CAPA, "change": Change, "document": Document}
PERMS = {"analyst": {"sample", "result", "reagent", "deviation"},
         "qa": {"deviation", "capa", "change", "document", "equipment", "sample", "reagent"},
         "admin": set(MODELS), "viewer": set()}

def log(user, action, rid, data):
    r = db.execute("SELECT hash FROM audit ORDER BY id DESC LIMIT 1").fetchone(); prev = r[0] if r else "GENESIS"
    at = datetime.now(timezone.utc).isoformat()
    h = hashlib.sha256("|".join([prev, at, user, action, str(rid), data]).encode()).hexdigest()
    db.execute("INSERT INTO audit(at,user,action,record,data,prev,hash) VALUES(?,?,?,?,?,?,?)", (at, user, action, rid, data, prev, h))

def add(kind, obj, user):
    data = obj.model_dump_json()
    with db:
        rid = db.execute("INSERT INTO records(kind,data) VALUES(?,?)", (kind, data)).lastrowid
        log(user, "create " + kind, rid, data)
    return rid

def get(kind, rid):
    r = db.execute("SELECT data FROM records WHERE id=? AND kind=?", (rid, kind)).fetchone()
    if not r: raise HTTPException(404, f"{kind} {rid} not found")
    return json.loads(r[0])

def rows(kind): return [{"id": i, **json.loads(d)} for i, d in db.execute("SELECT id,data FROM records WHERE kind=?", (kind,))]

def update(kind, rid, d, user, action):
    with db:
        db.execute("UPDATE records SET data=? WHERE id=?", (json.dumps(d), rid)); log(user, action, rid, json.dumps(d))

def need_role(role, *allowed):
    if role not in allowed: raise HTTPException(403, f"role '{role}' not permitted")

@app.post("/records/{kind}")
def create(kind: str, body: dict = Body(...), x_user: str = Header(), x_role: str = Header()):
    if kind not in MODELS: raise HTTPException(404, "unknown record type")
    if kind not in PERMS.get(x_role, set()): raise HTTPException(403, f"role '{x_role}' may not create {kind}")
    try: obj = MODELS[kind].model_validate(body)
    except ValidationError as e: raise HTTPException(422, json.loads(e.json()))
    if kind == "result":
        get("sample", obj.sample_id)
        if obj.equipment_id is not None and get("equipment", obj.equipment_id)["calibration_due"] < date.today().isoformat():
            raise HTTPException(409, "equipment out of calibration: result rejected")
        if obj.reagent_id is not None and get("reagent", obj.reagent_id)["expiry"] < date.today().isoformat():
            raise HTTPException(409, "reagent expired: result rejected")
        prior = [r["value"] for r in rows("result") if r["test"] == obj.test and r["low"] <= r["value"] <= r["high"]]
        rid = add(kind, obj, x_user); oos = not obj.low <= obj.value <= obj.high; oot = False; dev = None
        if not oos and len(prior) >= 5:
            m, s = statistics.mean(prior), statistics.stdev(prior); oot = s > 0 and abs(obj.value - m) > 3 * s
        if oos or oot:
            dev = add("deviation", Deviation(title=f"{'OOS' if oos else 'OOT'} result {rid} ({obj.test})", severity="major" if oos else "minor"), x_user)
        return {"id": rid, "oos": oos, "oot": oot, "deviation_id": dev}
    if kind == "capa": get("deviation", obj.deviation_id)
    return {"id": add(kind, obj, x_user)}

@app.get("/records/{kind}")
def records(kind: str):
    if kind not in MODELS: raise HTTPException(404, "unknown record type")
    return rows(kind)

@app.post("/capa/{rid}/close")
def close_capa(rid: int, x_user: str = Header(), x_role: str = Header()):
    need_role(x_role, "qa", "admin"); d = get("capa", rid); d["status"] = "done"; update("capa", rid, d, x_user, "close capa"); return d

@app.post("/deviations/{rid}/close")
def close_dev(rid: int, x_user: str = Header(), x_role: str = Header()):
    need_role(x_role, "qa", "admin"); d = get("deviation", rid)
    if any(c["deviation_id"] == rid and c["status"] != "done" for c in rows("capa")): raise HTTPException(409, "open CAPA linked to this deviation")
    d["status"] = "closed"; update("deviation", rid, d, x_user, "close deviation"); return d

def _digest(rid):
    return hashlib.sha256(db.execute("SELECT data FROM records WHERE id=?", (rid,)).fetchone()[0].encode()).hexdigest()

@app.post("/sign/{rid}")
def sign(rid: int, body: dict = Body(...), x_user: str = Header(), x_role: str = Header()):
    need_role(x_role, "qa", "admin")
    if not db.execute("SELECT 1 FROM records WHERE id=?", (rid,)).fetchone(): raise HTTPException(404, "record not found")
    meaning = body.get("meaning", "approved"); at = datetime.now(timezone.utc).isoformat()
    sig = hmac.new(SIGN_KEY, f"{x_user}|{rid}|{meaning}|{at}|{_digest(rid)}".encode(), hashlib.sha256).hexdigest()
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS sigs(id INTEGER PRIMARY KEY, record INT, user TEXT, meaning TEXT, at TEXT, sig TEXT)")
        db.execute("INSERT INTO sigs(record,user,meaning,at,sig) VALUES(?,?,?,?,?)", (rid, x_user, meaning, at, sig))
        log(x_user, "sign " + meaning, rid, sig)
    return {"record": rid, "user": x_user, "meaning": meaning, "at": at, "signature": sig[:16] + "..."}

@app.get("/sign/{rid}/verify")
def verify_sig(rid: int):
    out = []
    for u, m, at, s in db.execute("SELECT user,meaning,at,sig FROM sigs WHERE record=?", (rid,)):
        exp = hmac.new(SIGN_KEY, f"{u}|{rid}|{m}|{at}|{_digest(rid)}".encode(), hashlib.sha256).hexdigest()
        out.append({"user": u, "meaning": m, "valid_for_current_content": hmac.compare_digest(s, exp)})
    return out

@app.get("/equipment/overdue")
def overdue(): return [e for e in rows("equipment") if e["calibration_due"] < date.today().isoformat()]

@app.get("/reagents/expired")
def expired(): return [e for e in rows("reagent") if e["expiry"] < date.today().isoformat()]

@app.get("/audit")
def audit(): return db.execute("SELECT id,at,user,action,record FROM audit").fetchall()

@app.get("/audit/verify")
def verify():
    prev = "GENESIS"
    for i, at, user, action, rec, data, p, h in db.execute("SELECT id,at,user,action,record,data,prev,hash FROM audit ORDER BY id"):
        if p != prev or hashlib.sha256("|".join([p, at, user, action, str(rec), data]).encode()).hexdigest() != h: return {"valid": False, "first_bad_id": i}
        prev = h
    return {"valid": True}

@app.get("/metrics")
def metrics():
    dev, capa = rows("deviation"), rows("capa")
    return {"samples": len(rows("sample")), "results": len(rows("result")),
            "open_deviations": sum(d["status"] == "open" for d in dev), "open_capa": sum(c["status"] == "open" for c in capa),
            "overdue_equipment": len(overdue()), "expired_reagents": len(expired()),
            "oos_deviations": sum(d["title"].startswith("OOS") for d in dev), "audit_events": len(audit())}

def run():
    """Scripted API session used as evidence in the portfolio PDF."""
    from fastapi.testclient import TestClient
    c = TestClient(app); steps = []
    def call(label, method, url, role="analyst", user="a.chem", **kw):
        r = c.request(method, url, headers={"X-User": user, "X-Role": role}, **kw)
        try: j = r.json()
        except Exception: j = r.text
        steps.append((label, f"{method} {url}", r.status_code, json.dumps(j)[:90]))
        return r.json()
    s = call("Register sample", "POST", "/records/sample", json={"code": "S-001", "material": "API batch 17"})["id"]
    eq = call("Register HPLC (overdue)", "POST", "/records/equipment", role="qa", user="q.mgr", json={"name": "HPLC-02", "calibration_due": "2026-01-01"})["id"]
    call("Routine result", "POST", "/records/result", json={"sample_id": s, "test": "assay", "value": 99.8, "low": 95, "high": 105})
    for v in (100.1, 100.3, 99.6, 100.0, 99.9):
        c.post("/records/result", headers={"X-User": "a.chem", "X-Role": "analyst"}, json={"sample_id": s, "test": "assay", "value": v, "low": 95, "high": 105})
    call("Result on overdue instrument", "POST", "/records/result", json={"sample_id": s, "test": "assay", "value": 100.0, "low": 95, "high": 105, "equipment_id": eq})
    call("OOT result (inside spec)", "POST", "/records/result", json={"sample_id": s, "test": "assay", "value": 103.9, "low": 95, "high": 105})
    o = call("OOS result", "POST", "/records/result", json={"sample_id": s, "test": "assay", "value": 91.2, "low": 95, "high": 105})
    call("Analyst tries to raise CAPA", "POST", "/records/capa", json={"deviation_id": o["deviation_id"], "action": "x", "owner": "y"})
    cp = call("QA raises CAPA", "POST", "/records/capa", role="qa", user="q.mgr", json={"deviation_id": o["deviation_id"], "action": "Retrain on sample prep", "owner": "a.chem"})["id"]
    call("Close deviation (CAPA open)", "POST", f"/deviations/{o['deviation_id']}/close", role="qa", user="q.mgr")
    call("Close CAPA", "POST", f"/capa/{cp}/close", role="qa", user="q.mgr")
    call("Sign CAPA record", "POST", f"/sign/{cp}", role="qa", user="q.mgr", json={"meaning": "approved"})
    call("Close deviation", "POST", f"/deviations/{o['deviation_id']}/close", role="qa", user="q.mgr")
    v1 = c.get("/audit/verify").json(); m = c.get("/metrics").json()
    return dict(steps=steps, metrics=m, chain_valid=v1["valid"])
