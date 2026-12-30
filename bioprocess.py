"""Project 6 - Protein A breakthrough (Thomas model), cycle yield/clearance, resin ageing and cation-exchange pooling (synthetic)."""
import numpy as np, pandas as pd
from scipy.optimize import curve_fit
from scipy import stats

CV, C0, Q0, KTH, VD = 5.0, 5.0, 45.0, 0.10, 0.5      # mL bed, mg/mL feed, mg/mL capacity, mL/(mg min), mL dead volume
LN9 = np.log(9.0)

def thomas(v, q0, kth, flow):
    return 1.0 / (1.0 + np.exp(np.clip(kth / flow * (q0 * CV - C0 * (v - VD)), -60, 60)))

def dbc10(q0, kth, flow):
    return q0 - flow / kth * LN9 / (C0 * CV) * C0   # mg/mL resin at 10 % breakthrough (dead volume subtracted)

def breakthrough(rt_min, rng, noise=0.01):
    flow = CV / rt_min; v = np.arange(0, 70.01, 0.5); c = thomas(v, Q0, KTH, flow) + rng.normal(0, noise, v.size)
    (q0, k), cov = curve_fit(lambda x, a, b: thomas(x, a, b, flow), v, c, p0=[40, 0.05], bounds=([10, 0.005], [100, 1.0]))
    emp = np.interp(0.10, np.clip(c, 0, 1), v) if np.all(np.diff(np.clip(c, 0, 1)[:60]) >= -0.05) else np.nan
    return dict(rt=rt_min, flow=flow, v=v, c=c, q0=q0, kth=k, se=np.sqrt(np.diag(cov)), dbc_fit=dbc10(q0, k, flow), dbc_true=dbc10(Q0, KTH, flow))

def cycles(rng, n=40, fade=0.0035):
    rows = []
    for i in range(1, n + 1):
        q = Q0 * (1 - fade * i) * rng.normal(1, 0.012); flow = CV / 4.0
        dbc = dbc10(q, KTH, flow); vload = 0.8 * dbc * CV / C0 + VD
        vv = np.linspace(0, vload, 800); loss = C0 * np.trapezoid(thomas(vv, q, KTH, flow), vv)
        loaded = C0 * vload; bound = loaded - loss; pool = bound * rng.normal(0.95, 0.01)
        lrv = rng.normal(2.5, 0.12); hcp = 300000 / 10 ** lrv
        rows.append(dict(cycle=i, dbc10=dbc, load_mg=loaded, ft_loss_pct=loss / loaded * 100, yield_pct=pool / loaded * 100,
                         hcp_ppm=hcp, lrv=lrv, monomer_pct=rng.normal(98.3, 0.15)))
    return pd.DataFrame(rows)

def gaussians(x, *p):
    return sum(p[i] * np.exp(-0.5 * ((x - p[i + 1]) / p[i + 2]) ** 2) for i in range(0, len(p), 3))

IEX_TRUE = [(22.0, 8.0, 0.70), (68.0, 10.5, 0.80), (10.0, 13.0, 0.80)]     # area %, apex (CV), sigma (CV)

def iex(rng):
    x = np.linspace(2, 18, 800); comps = [a / (s * np.sqrt(2 * np.pi)) * np.exp(-0.5 * ((x - m) / s) ** 2) for a, m, s in IEX_TRUE]
    y = sum(comps) + rng.normal(0, 0.15, x.size)
    p0 = [a / (s * 2.5) for a, m, s in IEX_TRUE]; guess = [v for (a, m, s), h in zip(IEX_TRUE, p0) for v in (h * 0.8, m + 0.2, s * 1.1)]
    p, _ = curve_fit(gaussians, x, y, p0=guess)
    fit_comp = [p[i] * np.exp(-0.5 * ((x - p[i + 1]) / abs(p[i + 2])) ** 2) for i in (0, 3, 6)]
    area = np.array([abs(p[i] * p[i + 2]) * np.sqrt(2 * np.pi) for i in (0, 3, 6)]); pct = area / area.sum() * 100
    fw = [2.355 * abs(p[i + 2]) for i in (0, 3, 6)]; apex = [p[i + 1] for i in (0, 3, 6)]
    rs = 1.18 * (apex[1] - apex[0]) / (fw[0] + fw[1]); rs2 = 1.18 * (apex[2] - apex[1]) / (fw[1] + fw[2])
    best = None; dx = x[1] - x[0]; cum = [np.cumsum(c) * dx for c in comps]
    for i in range(0, 800, 8):
        for j in range(i + 8, 800, 8):
            a = [cm[j] - cm[i] for cm in cum]; purity = a[1] / sum(a); yld = a[1] / cum[1][-1]
            if purity >= 0.90 and (best is None or yld > best["recovery"]): best = dict(start=x[i], end=x[j], purity=purity, recovery=yld)
    return dict(x=x, y=y, comps=comps, fit=fit_comp, pct=pct, true_pct=[a for a, _, _ in IEX_TRUE], rs_acidic=rs, rs_basic=rs2, pool=best)

def run(seed=21):
    rng = np.random.default_rng(seed)
    bts = [breakthrough(rt, rng) for rt in (2.0, 4.0, 6.0)]
    cyc = cycles(rng); r = stats.linregress(cyc.cycle, cyc.dbc10)
    n80 = (0.8 * r.intercept - r.intercept) / r.slope
    base = cyc.yield_pct.iloc[:20]; mr = base.diff().abs().mean(); cl = base.mean()
    cyc["out"] = (cyc.yield_pct > cl + 2.66 * mr) | (cyc.yield_pct < cl - 2.66 * mr)
    return dict(bt=bts, cyc=cyc, reg=r, n80=n80, chart=(cl, mr), iex=iex(rng))

def make_figures(res, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.8))
    for b, c in zip(res["bt"], ["tab:blue", "tab:orange", "tab:green"]):
        ax[0].plot(b["v"], b["c"], ".", ms=2, color=c, alpha=.5)
        ax[0].plot(b["v"], thomas(b["v"], b["q0"], b["kth"], b["flow"]), color=c, lw=1.2, label=f"RT {b['rt']:.0f} min")
    ax[0].axhline(.1, color="k", ls=":", lw=.8); ax[0].set(xlabel="Load volume (mL)", ylabel="C/C0", title="(a) Breakthrough curves and Thomas fits"); ax[0].legend(fontsize=6.5)
    rt = [b["rt"] for b in res["bt"]]; ax[1].plot(rt, [b["dbc_true"] for b in res["bt"]], "k--o", ms=4, label="model truth")
    ax[1].plot(rt, [b["dbc_fit"] for b in res["bt"]], "r s", ms=5, label="fitted"); ax[1].set(xlabel="Residence time (min)", ylabel="DBC10 (mg/mL)", title="(b) Dynamic binding capacity"); ax[1].legend(fontsize=6.5)
    fig.tight_layout(); fig.savefig(f"{out}/p6_breakthrough.png", dpi=200); plt.close(fig)
    ix = res["iex"]; cyc = res["cyc"]; fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.6))
    ax[0].plot(ix["x"], ix["y"], lw=.6, color="grey")
    for f, n in zip(ix["fit"], ["acidic", "main", "basic"]): ax[0].plot(ix["x"], f, lw=1, label=n)
    if ix["pool"]: ax[0].axvspan(ix["pool"]["start"], ix["pool"]["end"], color="green", alpha=.15, label="pool")
    ax[0].set(xlabel="Column volumes", ylabel="A280 (a.u.)", title="(a) CEX variant profile"); ax[0].legend(fontsize=5.5)
    ax[1].plot(cyc.cycle, cyc.dbc10, "o", ms=3); xs = np.array([0, cyc.cycle.max()]); ax[1].plot(xs, res["reg"].intercept + res["reg"].slope * xs, "r-", lw=1)
    ax[1].set(xlabel="Cycle", ylabel="DBC10 (mg/mL)", title="(b) Resin ageing")
    cl, mr = res["chart"]; ax[2].plot(cyc.cycle, cyc.yield_pct, "o-", ms=3, lw=.6); ax[2].axhline(cl, color="g", lw=.8)
    for s in (1, -1): ax[2].axhline(cl + s * 2.66 * mr, color="r", ls="--", lw=.8)
    ax[2].set(xlabel="Cycle", ylabel="Step yield (%)", title="(c) Yield I-chart")
    fig.tight_layout(); fig.savefig(f"{out}/p6_cycles.png", dpi=200); plt.close(fig)
