"""Project 7 - Dissolution profile comparison (f2, bootstrap), release-model selection, acceptance staging and stability shelf-life (synthetic)."""
import numpy as np, pandas as pd
from scipy import stats
from scipy.optimize import curve_fit

TP = np.array([5, 10, 15, 20, 30, 45, 60, 90.0])
FORMS = {"Reference": (100.0, 16.0, 1.0), "Test A": (100.0, 18.0, 1.05), "Test B": (100.0, 32.0, 1.0)}   # Fmax, td (min), beta

def weibull(t, fmax, td, b): return fmax * (1 - np.exp(-(t / td) ** b))

def profiles(name, rng, n=12):
    fmax, td, b = FORMS[name]; u = td * np.exp(rng.normal(0, 0.05, n))
    return np.clip(np.array([weibull(TP, fmax, d, b) for d in u]) + rng.normal(0, 1.5, (n, TP.size)), 0, 105)

def f2(ref, test):
    """Moore and Flanner similarity factor on mean profiles; one point only after both exceed 85 %."""
    both = np.where((ref >= 85) & (test >= 85))[0]; end = both[0] + 1 if both.size else ref.size
    d = ref[:end] - test[:end]
    return 50 * np.log10(100 / np.sqrt(1 + np.mean(d ** 2))), end

def cv_check(a, b):
    cv = np.vstack([a.std(0, ddof=1) / a.mean(0), b.std(0, ddof=1) / b.mean(0)]) * 100
    return bool(cv[:, 0].max() <= 20 and cv[:, 1:].max() <= 10), cv

def bootstrap_f2(ref, test, rng, B=2000):
    _, end = f2(ref.mean(0), test.mean(0)); vals = []
    for _ in range(B):
        r = ref[rng.integers(0, len(ref), len(ref))].mean(0); t = test[rng.integers(0, len(test), len(test))].mean(0)
        d = r[:end] - t[:end]; vals.append(50 * np.log10(100 / np.sqrt(1 + np.mean(d ** 2))))
    return np.array(vals)

def fit_models(mean):
    out = {}; y = mean; n = TP.size
    def rec(name, f, p0, k, t=TP, yy=y, bounds=(-np.inf, np.inf)):
        p, _ = curve_fit(f, t, yy, p0=p0, bounds=bounds, maxfev=20000); ssr = float(((yy - f(t, *p)) ** 2).sum()); m = t.size
        full = m == n; dof = m - k
        out[name] = dict(params=p, ssr=ssr, n_points=m, fn=f,
                         aic=m * np.log(ssr / m) + 2 * k if full else np.nan,       # AIC only comparable on the full data set
                         r2adj=1 - (ssr / dof) / (((yy - yy.mean()) ** 2).sum() / (m - 1)) if dof > 0 else np.nan)
    rec("Zero order", lambda t, k: k * t, [1.0], 1)
    rec("First order", lambda t, k: 100 * (1 - np.exp(-k * t)), [0.05], 1)
    rec("Higuchi", lambda t, k: k * np.sqrt(t), [10.0], 1)
    sel = y <= 70; rec("Korsmeyer-Peppas", lambda t, k, nn: k * t ** nn, [5.0, 0.7], 2, TP[sel], y[sel])
    rec("Weibull", weibull, [100, 20, 1.0], 3, bounds=([50, 1, .3], [120, 200, 3]))
    return out

def acceptance(units, q=80.0, col=5):
    """Simplified two-stage acceptance at one time point (Q = 80 % at 45 min): S1 = 6 units each >= Q+5; S2 = 12 units mean >= Q, none < Q-15."""
    v = units[:, col]
    if np.all(v[:6] >= q + 5): return "S1 pass"
    return "S2 pass" if v.mean() >= q and np.all(v >= q - 15) else "Fail"

def shelf_life(t, y, limit, lower=True, cap=36.0):
    t = np.asarray(t, float); y = np.asarray(y, float); r = stats.linregress(t, y); n = t.size
    s = np.sqrt(((y - (r.intercept + r.slope * t)) ** 2).sum() / (n - 2)); tc = stats.t.ppf(0.95, n - 2)
    grid = np.arange(0, cap + 0.01, 0.1); se = s * np.sqrt(1 / n + (grid - t.mean()) ** 2 / ((t - t.mean()) ** 2).sum())
    mean = r.intercept + r.slope * grid; bound = mean - tc * se if lower else mean + tc * se
    bad = np.where(bound < limit)[0] if lower else np.where(bound > limit)[0]
    return dict(r=r, grid=grid, mean=mean, bound=bound, shelf=float(grid[bad[0]]) if bad.size else cap, capped=not bad.size, s=s)

def run(seed=31):
    rng = np.random.default_rng(seed); P = {k: profiles(k, rng) for k in FORMS}; ref = P["Reference"]
    comp = []
    for k in ("Test A", "Test B"):
        val, end = f2(ref.mean(0), P[k].mean(0)); ok, cv = cv_check(ref, P[k]); bs = bootstrap_f2(ref, P[k], rng)
        tt = stats.ttest_ind(P[k][:, 4], ref[:, 4], equal_var=False); d = P[k][:, 4].mean() - ref[:, 4].mean()
        se = np.sqrt(P[k][:, 4].var(ddof=1) / 12 + ref[:, 4].var(ddof=1) / 12); ci = (d - 1.7 * se, d + 1.7 * se)
        comp.append(dict(test=k, f2=val, points=end, cv_ok=ok, f2_boot_p5=np.percentile(bs, 5), boot=bs, d30=d, ci30=ci, p30=tt.pvalue))
    models = fit_models(ref.mean(0)); acc = {k: acceptance(P[k]) for k in FORMS}
    months = np.array([0, 3, 6, 9, 12, 18, 24.0]); stab = {}
    for b in range(3):
        assay = 100.2 + rng.normal(0, .3) - (0.18 + rng.normal(0, .02)) * months + rng.normal(0, .25, months.size)
        deg = 0.05 + (0.012 + rng.normal(0, .001)) * months + rng.normal(0, .02, months.size)
        stab[f"Batch {b+1}"] = dict(months=months, assay=assay, deg=deg, a=shelf_life(months, assay, 95.0, True), d=shelf_life(months, deg, 0.5, False))
    claim = min(min(v["a"]["shelf"] for v in stab.values()), min(v["d"]["shelf"] for v in stab.values()))
    return dict(P=P, comp=comp, models=models, acc=acc, stab=stab, claim=claim)

def make_figures(res, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.7))
    for (k, v), c in zip(res["P"].items(), ["k", "tab:blue", "tab:red"]):
        ax[0].errorbar(TP, v.mean(0), v.std(0, ddof=1), fmt="o", ms=3, color=c, lw=.8, capsize=2, label=k)
    ts = np.linspace(0, 90, 100); w = res["models"]["Weibull"]; ax[0].plot(ts, w["fn"](ts, *w["params"]), "k-", lw=.7)
    ax[0].set(xlabel="Time (min)", ylabel="Dissolved (%)", title="(a) Profiles (mean +/- SD, n=12)"); ax[0].legend(fontsize=6)
    for c, col in zip(res["comp"], ["tab:blue", "tab:red"]): ax[1].hist(c["boot"], bins=30, alpha=.6, color=col, label=f"{c['test']} f2={c['f2']:.0f}")
    ax[1].axvline(50, color="k", ls="--", lw=.8); ax[1].set(xlabel="Bootstrap f2", ylabel="Count", title="(b) f2 bootstrap"); ax[1].legend(fontsize=6)
    mod = res["models"]; names = [k for k in mod if np.isfinite(mod[k]["aic"])]; ax[2].barh(names, [mod[n]["aic"] - min(mod[m_]["aic"] for m_ in names) for n in names], color="grey"); ax[2].set(xlabel="Delta AIC (lower is better)", title="(c) Reference model fit"); ax[2].tick_params(axis="y", labelsize=6)
    fig.tight_layout(); fig.savefig(f"{out}/p7_dissolution.png", dpi=200); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.7)); k = "Batch 1"; s = res["stab"][k]
    for nm, (key, lim, lab) in enumerate([("a", 95.0, "Assay (% label)"), ("d", 0.5, "Degradant (%)")]):
        r = s[key]; y = s["assay"] if key == "a" else s["deg"]; ax[nm].plot(s["months"], y, "o", ms=4)
        ax[nm].plot(r["grid"], r["mean"], "k-", lw=1); ax[nm].plot(r["grid"], r["bound"], "r--", lw=1, label="one-sided 95 % bound")
        ax[nm].axhline(lim, color="g", lw=.9, label="limit"); ax[nm].axvline(r["shelf"], color="r", ls=":", lw=.8)
        ax[nm].set(xlabel="Months", ylabel=lab, title=f"({'ab'[nm]}) {k}: shelf life {r['shelf']:.1f} mo"); ax[nm].legend(fontsize=6)
    fig.tight_layout(); fig.savefig(f"{out}/p7_stability.png", dpi=200); plt.close(fig)
