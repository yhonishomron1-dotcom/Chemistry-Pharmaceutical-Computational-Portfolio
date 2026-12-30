"""Project 8 - Chemical register, GHS pictogram mapping, semi-quantitative risk scoring, segregation checks, SDS review and incident/CAPA tracking.
ILLUSTRATIVE: H-statements and scores are for demonstration; always use the supplier SDS and a suitable and sufficient COSHH assessment."""
import re, sqlite3
from datetime import date, timedelta
import numpy as np, pandas as pd

# name, CAS, H-statements, form/volatility, qty (L or kg), frequency, ventilation, class, cabinet, SDS date
SEED = [
 ("Acetonitrile", "75-05-8", "H225 H302+H312+H332 H319", "high", 20, "daily", "bench", "flammable", "Flammables-1", "2024-03-01"),
 ("Methanol", "67-56-1", "H225 H301+H311+H331 H370", "high", 20, "daily", "bench", "flammable", "Flammables-1", "2023-11-15"),
 ("Acetone", "67-64-1", "H225 H319 H336", "high", 5, "weekly", "bench", "flammable", "Flammables-1", "2024-05-20"),
 ("Dichloromethane", "75-09-2", "H315 H319 H336 H351 H373", "high", 2.5, "weekly", "fume_hood", "general", "Flammables-1", "2022-06-10"),
 ("Ethanol", "64-17-5", "H225 H319", "high", 10, "daily", "bench", "flammable", "Flammables-1", "2024-08-01"),
 ("Toluene", "108-88-3", "H225 H304 H315 H336 H361d H373 H411", "high", 2.5, "monthly", "fume_hood", "flammable", "Flammables-1", "2021-09-30"),
 ("n-Hexane", "110-54-3", "H225 H304 H315 H336 H361f H373 H411", "high", 2.5, "monthly", "fume_hood", "flammable", "Flammables-1", "2024-01-12"),
 ("Tetrahydrofuran", "109-99-9", "H225 H302 H319 H335 H336 H351", "high", 2.5, "weekly", "fume_hood", "flammable", "Flammables-1", "2024-02-02"),
 ("Diethyl ether", "60-29-7", "H224 H302 H336", "high", 1, "monthly", "fume_hood", "flammable", "Flammables-1", "2023-03-03"),
 ("Isopropanol", "67-63-0", "H225 H319 H336", "high", 10, "daily", "bench", "flammable", "Flammables-1", "2025-01-10"),
 ("Ethyl acetate", "141-78-6", "H225 H319 H336", "high", 5, "weekly", "bench", "flammable", "Flammables-1", "2024-09-09"),
 ("Hydrochloric acid 37%", "7647-01-0", "H290 H314 H335", "medium", 2.5, "weekly", "fume_hood", "acid", "Acids-1", "2024-04-04"),
 ("Sulfuric acid 98%", "7664-93-9", "H290 H314", "low", 2.5, "monthly", "bench", "acid", "Acids-1", "2022-12-12"),
 ("Phosphoric acid 85%", "7664-38-2", "H290 H314", "low", 2.5, "weekly", "bench", "acid", "Acids-1", "2025-02-02"),
 ("Trifluoroacetic acid", "76-05-1", "H314 H332 H412", "high", 0.5, "weekly", "fume_hood", "acid", "Acids-1", "2024-06-06"),
 ("Formic acid", "64-18-6", "H226 H302 H314 H331", "high", 1, "daily", "fume_hood", "acid", "Acids-1", "2023-10-10"),
 ("Acetic acid glacial", "64-19-7", "H226 H314", "high", 2.5, "weekly", "bench", "acid", "Acids-1", "2024-07-07"),
 ("Sodium hydroxide", "1310-73-2", "H290 H314", "low", 1, "weekly", "bench", "base", "Bases-1", "2025-03-03"),
 ("Ammonia solution 25%", "1336-21-6", "H314 H335 H400", "high", 1, "monthly", "fume_hood", "base", "Acids-1", "2024-11-11"),   # seeded mis-storage
 ("Sodium azide", "26628-22-8", "H300 H310 H373 H410", "low", 0.1, "monthly", "bench", "azide", "Acids-1", "2020-08-08"),             # seeded mis-storage
 ("Formaldehyde 37%", "50-00-0", "H301+H311+H331 H314 H317 H341 H350", "medium", 1, "monthly", "fume_hood", "toxic", "Toxics-1", "2024-10-10"),
 ("Acrylamide", "79-06-1", "H301 H312+H332 H315 H319 H317 H340 H350 H361f H372", "low", 0.25, "monthly", "bench", "toxic", "Toxics-1", "2023-01-01"),
 ("Potassium permanganate", "7722-64-7", "H272 H302 H314 H410", "low", 0.5, "monthly", "bench", "oxidiser", "Oxidisers-1", "2024-12-12"),
 ("Sodium chloride", "7647-14-5", "", "low", 5, "daily", "bench", "general", "General-1", "2025-06-06")]

H_SCORE = {"H300": 5, "H310": 5, "H330": 5, "H340": 5, "H350": 5, "H360": 5, "H301": 4, "H311": 4, "H331": 4, "H341": 4, "H351": 4, "H361": 4,
           "H370": 4, "H372": 4, "H314": 4, "H318": 4, "H224": 4, "H225": 3, "H226": 2, "H272": 3, "H302": 2, "H312": 2, "H332": 2, "H304": 3,
           "H371": 3, "H373": 3, "H317": 2, "H315": 2, "H319": 2, "H335": 2, "H336": 2, "H290": 2, "H400": 2, "H410": 3, "H411": 2, "H412": 1}
PICTO = {"GHS02 Flammable": {"H224", "H225", "H226"}, "GHS03 Oxidiser": {"H272"}, "GHS05 Corrosive": {"H290", "H314", "H318"},
         "GHS06 Acute toxic": {"H300", "H310", "H330", "H301", "H311", "H331"}, "GHS07 Harmful/irritant": {"H302", "H312", "H332", "H315", "H319", "H335", "H336", "H317"},
         "GHS08 Health hazard": {"H304", "H340", "H341", "H350", "H351", "H360", "H361", "H370", "H371", "H372", "H373"}, "GHS09 Environment": {"H400", "H410", "H411"}}
CMR = {"H340", "H341", "H350", "H351", "H360", "H361"}
CONFLICTS = [("acid", "base"), ("azide", "acid"), ("oxidiser", "flammable")]
QTY = [(0.1, 1), (1, 2), (5, 3), (20, 4)]; VOL = {"low": 1, "medium": 3, "high": 5}; FREQ = {"daily": 5, "weekly": 3, "monthly": 2, "rarely": 1}

def parse_h(s): return sorted({h[:4] for h in re.findall(r"H\d{3}", s or "")})

def pictograms(h): return sorted(k for k, v in PICTO.items() if v & set(h))

def hazard_score(h): return max([H_SCORE.get(x, 1) for x in h], default=1)

def exposure_score(qty, vol, freq, vent):
    q = next((s for lim, s in QTY if qty < lim), 5)
    e = int(np.floor((q + VOL[vol] + FREQ[freq]) / 3 + 0.5))
    if vent in ("fume_hood", "LEV"): e -= 1
    return int(min(5, max(1, e)))

def level(r, h=1):
    lv = "Low" if r <= 4 else "Medium" if r <= 9 else "High" if r <= 15 else "Very high"
    return "High" if h >= 5 and lv in ("Low", "Medium") else lv      # precautionary floor for H = 5 (acute tox 1-2, CMR 1)

def controls(h, vol, vent, cls):
    c = []
    if hazard_score(h) >= 4 and vol in ("high", "medium") and vent == "bench": c.append("Move work to fume cupboard/LEV")
    if set(h) & CMR: c.append("Consider substitution; restrict access; review health surveillance")
    if set(h) & {"H224", "H225", "H226"}: c.append("Flammables cabinet; remove ignition sources")
    if "H314" in h: c.append("Eye/face protection, chemical gloves, eyewash")
    if set(h) & {"H300", "H310", "H330", "H301", "H311", "H331"}: c.append("Locked storage; spill kit; restricted access")
    if "H272" in h: c.append("Segregate from flammables and organics")
    return "; ".join(c) or "Standard laboratory controls"

def build_db(seed=5, asof=date(2026, 12, 28)):
    db = sqlite3.connect(":memory:")
    db.executescript("""CREATE TABLE chem(id INTEGER PRIMARY KEY, name TEXT, cas TEXT, h TEXT, vol TEXT, qty REAL, freq TEXT, vent TEXT, cls TEXT, cabinet TEXT, sds TEXT);
    CREATE TABLE incident(id INTEGER PRIMARY KEY, day TEXT, chem_id INT, kind TEXT, severity INT, capa_id INT);
    CREATE TABLE capa(id INTEGER PRIMARY KEY, incident_id INT, opened TEXT, closed TEXT, action TEXT);""")
    db.executemany("INSERT INTO chem(name,cas,h,vol,qty,freq,vent,cls,cabinet,sds) VALUES(?,?,?,?,?,?,?,?,?,?)",
                   [(n, c, h, v, q, f, ve, cl, ca, s) for n, c, h, v, q, f, ve, cl, ca, s in SEED])
    rng = np.random.default_rng(seed); kinds = ["spill", "exposure", "near miss", "storage non-conformance"]; start = date(2025, 7, 1)
    for _ in range(16):
        d = start + timedelta(days=int(rng.integers(0, 540))); cid = int(rng.integers(1, len(SEED) + 1)); k = kinds[int(rng.integers(0, 4))]
        add_incident(db, d.isoformat(), cid, k, int(rng.choice([1, 2, 3], p=[.5, .35, .15])), rng, asof)
    return db

def add_incident(db, day, chem_id, kind, severity, rng=None, asof=date(2026, 12, 28)):
    cur = db.execute("INSERT INTO incident(day,chem_id,kind,severity) VALUES(?,?,?,?)", (day, chem_id, kind, severity)); iid = cur.lastrowid
    if severity >= 2:                                                      # rule: severity >= 2 opens a CAPA
        d0 = date.fromisoformat(day); dur = int(rng.integers(10, 90)) if rng is not None else 30; close = d0 + timedelta(days=dur)
        cc = close.isoformat() if close <= asof else None
        c = db.execute("INSERT INTO capa(incident_id,opened,closed,action) VALUES(?,?,?,?)", (iid, day, cc, "Investigate and implement controls")).lastrowid
        db.execute("UPDATE incident SET capa_id=? WHERE id=?", (c, iid))
    return iid

def register(db):
    df = pd.read_sql("SELECT * FROM chem", db); df["hl"] = df.h.map(parse_h)
    df["pictograms"] = df.hl.map(pictograms); df["H"] = df.hl.map(hazard_score)
    df["E"] = [exposure_score(q, v, f, ve) for q, v, f, ve in zip(df.qty, df.vol, df.freq, df.vent)]
    df["risk"] = df.H * df.E; df["level"] = [level(r, h) for r, h in zip(df.risk, df.H)]
    df["controls"] = [controls(h, v, ve, c) for h, v, ve, c in zip(df.hl, df.vol, df.vent, df.cls)]
    return df

def segregation_findings(df):
    out = []
    for cab, g in df.groupby("cabinet"):
        cl = {c: list(g[(g.cls == c) | ((c == "flammable") & g.hl.map(lambda h: bool(set(h) & {"H224", "H225", "H226"})))].name) for c in set(g.cls) | {"flammable"}}
        for a, b in CONFLICTS:
            if cl.get(a) and cl.get(b) and not (a == "oxidiser" and not cl[a]): out.append(dict(cabinet=cab, pair=f"{a} / {b}", incompatible=f"{', '.join(cl[a][:3])} with {', '.join(cl[b][:3])}"))
    return pd.DataFrame(out)

def sds_overdue(df, asof, years=3): return df[pd.to_datetime(df.sds) < pd.Timestamp(asof) - pd.DateOffset(years=years)][["name", "sds"]]

def run(asof=date(2026, 12, 28)):
    db = build_db(asof=asof); df = register(db)
    inc = pd.read_sql("SELECT i.*, c.opened, c.closed FROM incident i LEFT JOIN capa c ON c.id=i.capa_id", db)
    inc["month"] = pd.to_datetime(inc.day).dt.to_period("M")
    cl = inc.dropna(subset=["closed"]); ttc = (pd.to_datetime(cl.closed) - pd.to_datetime(cl.opened)).dt.days
    open_capa = inc[inc.capa_id.notna() & inc.closed.isna()]
    od = ((pd.Timestamp(asof) - pd.to_datetime(open_capa.opened)).dt.days > 60).sum()
    pics = pd.Series([p for l in df.pictograms for p in l]).value_counts()
    return dict(db=db, reg=df, seg=segregation_findings(df), sds=sds_overdue(df, asof), inc=inc, mean_ttc=ttc.mean(), open_capa=len(open_capa),
                overdue_capa=int(od), pics=pics, levels=df.level.value_counts().reindex(["Low", "Medium", "High", "Very high"], fill_value=0))

def make_figures(res, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    df = res["reg"]; fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.3), gridspec_kw=dict(width_ratios=[1.4, 1]))
    cols = {1: "#c8e6c9", 2: "#c8e6c9", 3: "#fff59d", 4: "#fff59d", 6: "#ffcc80", 8: "#ffcc80", 9: "#ffcc80", 12: "#ffcc80", 15: "#ffcc80"}
    for h in range(1, 6):
        for e in range(1, 6): ax[0].add_patch(plt.Rectangle((e - .5, h - .5), 1, 1, color={"Low": "#c8e6c9", "Medium": "#fff59d", "High": "#ffcc80", "Very high": "#ef9a9a"}[level(h * e)]))
    rng = np.random.default_rng(0)
    for _, r in df.iterrows():
        x, y = r.E + rng.uniform(-.3, .3), r.H + rng.uniform(-.3, .3); ax[0].plot(x, y, "ko", ms=3)
        if r.risk >= 12: ax[0].text(x + .05, y + .05, r["name"].split()[0], fontsize=5.5)
    ax[0].set(xlim=(.5, 5.5), ylim=(.5, 5.5), xlabel="Exposure score (E)", ylabel="Hazard score (H)", title="(a) Risk matrix, R = H x E")
    lv = res["levels"]; ax[1].bar(lv.index, lv.values, color=["#66bb6a", "#fdd835", "#fb8c00", "#e53935"]); ax[1].set(ylabel="Number of chemicals", title="(b) Risk levels"); ax[1].tick_params(axis="x", labelsize=7)
    fig.tight_layout(); fig.savefig(f"{out}/p8_risk.png", dpi=200); plt.close(fig)
    inc = res["inc"]; fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.6)); p = res["pics"].sort_values()
    ax[0].barh(list(p.index), p.values, color="grey"); ax[0].set(xlabel="Chemicals carrying pictogram", title="(a) GHS pictograms in register"); ax[0].tick_params(axis="y", labelsize=6)
    m = inc.groupby("month").size(); idx = pd.period_range("2025-07", "2026-12", freq="M"); m = m.reindex(idx, fill_value=0)
    ax[1].bar(range(len(m)), m.values, color="tab:blue"); ax[1].set(xticks=range(0, len(m), 3), xticklabels=[str(x) for x in m.index[::3]], ylabel="Incidents", title="(b) Incidents per month"); ax[1].tick_params(axis="x", labelsize=6, rotation=30)
    fig.tight_layout(); fig.savefig(f"{out}/p8_incidents.png", dpi=200); plt.close(fig)
