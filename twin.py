"""Project 4 - Simulated continuous heated, stirred tank: dynamic model, PI control, faults, SPC and energy-balance monitoring."""
import numpy as np, pandas as pd
CP, M, F, T_IN, SP, QMAX = 4.18, 500.0, 10.0, 20.0, 50.0, 1500.0   # kJ/kg/K, kg, kg/s, C, C, kW
Q_NOM = F * CP * (SP - T_IN)                                         # 1254 kW
KP, KI = 100.0, 2.0                                                  # kW/K, kW/(K s)
SPEC = (48.0, 52.0); TAU = M / F
SCENARIOS = {"normal": {}, "disturbance": {"dist": True}, "efficiency": {"eff": 0.85}, "capacity": {"qmax": 0.75},
             "open_loop_fault": {"open": True, "eff": 0.75}}

def simulate(scenario="normal", t_fault_min=150, minutes=240, seed=7, noise=True):
    cfg = SCENARIOS[scenario]; n = minutes * 60; rng = np.random.default_rng(seed)
    T, I = SP, Q_NOM; rec = np.zeros((n, 5))
    for k in range(n):
        fault = k >= t_fault_min * 60
        tin = T_IN - (5.0 if cfg.get("dist") and 3600 <= k < 4200 else 0.0)
        qmax = QMAX * (cfg.get("qmax", 1.0) if fault else 1.0); eff = cfg.get("eff", 1.0) if fault else 1.0
        tm = T + (rng.normal(0, 0.2) if noise else 0.0); tinm = tin + (rng.normal(0, 0.1) if noise else 0.0)
        if cfg.get("open"): u = min(Q_NOM, qmax)
        else:
            e = SP - tm; uu = KP * e + I; u = min(max(uu, 0.0), qmax)
            if u == uu or (uu > qmax and e < 0) or (uu < 0 and e > 0): I += KI * e
        T += (F * CP * (tin - T) + u * eff) / (M * CP)
        rec[k] = (tm, tinm, u, qmax, T)
    s = pd.DataFrame(rec, columns=["temp", "tin", "u", "qmax", "true_T"]); s["t_s"] = np.arange(n)
    m = s.groupby(s.t_s // 60).mean(); m.index.name = "min"
    base = m.temp.iloc[:50]; mr = base.diff().abs().mean(); cl = base.mean()
    m["ucl"], m["lcl"] = cl + 2.66 * mr, cl - 2.66 * mr
    out = ((m.temp > m.ucl) | (m.temp < m.lcl)).astype(int)
    m["spc1"] = out.astype(bool); m["spc3"] = out.rolling(3).sum().eq(3)
    m["resid"] = (m.u - F * CP * (m.temp - m.tin)).rolling(10).mean(); m["resid_alert"] = m.resid > 0.05 * Q_NOM
    m["low_alarm"] = (m.temp < SPEC[0]).rolling(2).sum().eq(2)
    m["sat"] = (m.u >= 0.99 * m.qmax).rolling(5).sum().eq(5) & (m.u < Q_NOM * 1.2)
    pre = s.temp[: t_fault_min * 60]; mu, sd = pre.mean(), pre.std()
    cpk = min(SPEC[1] - mu, mu - SPEC[0]) / (3 * sd)
    last = m.iloc[-60:]; eff_meas = float((F * CP * (last.temp - last.tin) / last.u).mean())
    return dict(scenario=scenario, s=s, m=m, t_fault=t_fault_min, cpk=cpk, mean=mu, sd=sd, heater_effectiveness=eff_meas)

def first_after(m, col, t0):
    x = m.index[(m[col]) & (m.index >= t0)]
    return int(x[0]) if len(x) else None

def detection_table(results):
    rows = []
    for r in results:
        m, t0 = r["m"], r["t_fault"]
        d = {"scenario": r["scenario"]}
        for lab, col in [("SPC 3-in-row", "spc3"), ("SPC single point", "spc1"), ("Low-temp alarm (<48 C)", "low_alarm"),
                         ("Energy residual", "resid_alert"), ("Heater saturation", "sat")]:
            a = first_after(m, col, t0); d[lab] = "-" if a is None else f"+{a - t0} min"
            d[lab + " (pre-fault false)"] = int(m[col].loc[:t0 - 1].sum())
        rows.append(d)
    return pd.DataFrame(rows)

def run():
    names = ["normal", "disturbance", "efficiency", "capacity", "open_loop_fault"]
    res = {n: simulate(n) for n in names}
    clean = simulate("open_loop_fault", noise=False)
    return dict(res=res, table=detection_table(res.values()), clean=clean)

def make_figures(out_res, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    R = out_res["res"]; t0 = 150
    fig, ax = plt.subplots(3, 1, figsize=(7.4, 5.8), sharex=True)
    for n, lab, c in [("open_loop_fault", "Open loop, heater duty 75 %", "tab:red"), ("capacity", "PI control, capacity limit 75 %", "tab:orange"),
                      ("efficiency", "PI control, efficiency 85 %", "tab:green"), ("normal", "Normal operation", "grey")]:
        ax[0].plot(R[n]["m"].temp, lw=1, color=c, label=lab)
    ax[0].axhline(R["normal"]["m"].ucl.iloc[0], ls=":", color="k", lw=.8); ax[0].axhline(R["normal"]["m"].lcl.iloc[0], ls=":", color="k", lw=.8)
    ax[0].axhline(48, ls="--", color="r", lw=.8); ax[0].set(ylabel="Temperature (C)", title="(a) Minute-mean temperature; dotted = SPC limits, dashed = low alarm"); ax[0].legend(fontsize=6.5, loc="lower left")
    for n, c in [("capacity", "tab:orange"), ("efficiency", "tab:green"), ("normal", "grey")]: ax[1].plot(R[n]["m"].u, color=c, lw=1)
    ax[1].axhline(QMAX, color="k", lw=.8); ax[1].axhline(QMAX * .75, color="r", ls="--", lw=.8)
    ax[1].set(ylabel="Heater command (kW)", title="(b) Controller output; solid = capacity, dashed = reduced capacity")
    for n, c in [("capacity", "tab:orange"), ("efficiency", "tab:green"), ("normal", "grey")]: ax[2].plot(R[n]["m"].resid, color=c, lw=1)
    ax[2].axhline(.05 * Q_NOM, color="r", ls="--", lw=.8); ax[2].set(ylabel="Energy residual (kW)", xlabel="Time (min)", title="(c) Rolling energy-balance residual; dashed = 5 % alert threshold")
    for a in ax: a.axvline(t0, color="k", lw=.6, alpha=.5)
    fig.tight_layout(); fig.savefig(f"{out}/p4_scenarios.png", dpi=200); plt.close(fig)
    cl = out_res["clean"]; s = cl["s"]; tt = (s.t_s[t0 * 60:] - t0 * 60) / 60; tss = T_IN + Q_NOM * .75 / (F * CP)
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.6))
    ax[0].plot(tt[:1800], s.true_T[t0 * 60:t0 * 60 + 1800], label="simulation (noise-free)")
    ax[0].plot(tt[:1800], tss + (SP - tss) * np.exp(-(tt[:1800] * 60) / TAU), "r--", lw=1, label=f"analytic, tau = {TAU:.0f} s")
    ax[0].set(xlabel="Minutes after fault", ylabel="Temperature (C)", title="(a) Open-loop duty 100 -> 75 %"); ax[0].legend(fontsize=6.5)
    d = R["disturbance"]["s"].iloc[3400:4700]; ax[1].plot(d.t_s / 60, d.temp, lw=.5, color="grey"); ax[1].plot(d.t_s / 60, d.true_T, lw=1.2, color="tab:blue")
    ax[1].axvspan(60, 70, color="orange", alpha=.15); ax[1].set(xlabel="Time (min)", ylabel="Temperature (C)", title="(b) PI rejection of -5 K feed step")
    fig.tight_layout(); fig.savefig(f"{out}/p4_response.png", dpi=200); plt.close(fig)
