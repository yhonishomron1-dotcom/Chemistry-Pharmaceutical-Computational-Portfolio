"""Project 1 - HPLC-style data processing and method-performance evaluation (synthetic data)."""
import numpy as np, pandas as pd
from scipy import sparse, stats
from scipy.sparse.linalg import spsolve
from scipy.signal import peak_widths, savgol_filter

T = np.linspace(0.0, 10.0, 2000)                      # retention time axis, min
PEAKS = {"Impurity A": 2.6, "Analyte": 4.0, "Impurity B": 5.8}
SIGMA, NOMINAL, SPEC = 0.10, 50.0, (95.0, 105.0)      # peak sigma (min), ug/mL, % label claim

def gauss(t, c, s): return np.exp(-0.5 * ((t - c) / s) ** 2)

def als_baseline(y, lam=1e8, p=0.001, n_iter=15):
    """Asymmetric least squares baseline (Eilers and Boelens, 2005)."""
    L = y.size
    D = sparse.diags([1.0, -2.0, 1.0], [0, -1, -2], shape=(L, L - 2), format="csc")
    H = lam * (D @ D.T); w = np.ones(L)
    for _ in range(n_iter):
        z = spsolve((sparse.diags(w, format="csc") + H).tocsc(), w * y)
        w = p * (y > z) + (1 - p) * (y <= z)
    return z

def chromatogram(conc, rng, day=1.0, noise=0.05, injection_rsd=0.008):
    amp = conc * day * rng.normal(1.0, injection_rsd)
    y = amp * gauss(T, 4.0, SIGMA) + 0.006 * amp * gauss(T, 2.6, SIGMA) + 0.004 * amp * gauss(T, 5.8, 0.11)
    base = 1.0 + 0.12 * T - 0.008 * T ** 2
    return y + base + rng.normal(0, noise, T.size), base

def integrate(yc, rt0, tol=0.5):
    ys = savgol_filter(yc, 21, 3)
    idx = np.where(np.abs(T - rt0) <= tol)[0]
    i = idx[np.argmax(ys[idx])]
    w = peak_widths(ys, [i], rel_height=0.5)[0][0]            # FWHM in samples
    lo, hi = int(max(i - 3 * w, 0)), int(min(i + 3 * w, T.size - 1))
    fwhm = w * (T[1] - T[0])
    return dict(rt=T[i], height=ys[i], area=np.trapezoid(yc[lo:hi + 1], T[lo:hi + 1]),
                fwhm=fwhm, plates=5.54 * (T[i] / fwhm) ** 2, lo=lo, hi=hi)

def process(y):
    bl = als_baseline(y); yc = y - bl
    return bl, yc, {n: integrate(yc, rt) for n, rt in PEAKS.items()}

def calibrate(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float); n = x.size
    r = stats.linregress(x, y); fit = r.intercept + r.slope * x; res = y - fit
    syx = np.sqrt((res ** 2).sum() / (n - 2)); t = stats.t.ppf(0.975, n - 2)
    lv = np.unique(x); k = lv.size
    sspe = sum(((y[x == l] - y[x == l].mean()) ** 2).sum() for l in lv)
    sslof = (res ** 2).sum() - sspe
    F = (sslof / (k - 2)) / (sspe / (n - k))
    return dict(slope=r.slope, intercept=r.intercept, r2=r.rvalue ** 2, syx=syx,
                slope_ci=(r.slope - t * r.stderr, r.slope + t * r.stderr),
                lod_reg=3.3 * syx / r.slope, loq_reg=10 * syx / r.slope,
                lof_F=F, lof_p=stats.f.sf(F, k - 2, n - k), shapiro_p=stats.shapiro(res).pvalue,
                hetero_rho=stats.spearmanr(x, np.abs(res))[0], residuals=res, fit=fit, x=x, y=y, n=n)

def measure(conc, rng, cal, day=1.0):
    y, _ = chromatogram(conc, rng, day)
    a = process(y)[2]["Analyte"]["area"]
    return (a - cal["intercept"]) / cal["slope"]

def precision(rng, cal):
    rep = np.array([measure(NOMINAL, rng, cal) for _ in range(6)])
    data = np.array([[measure(NOMINAL, rng, cal, d) for _ in range(6)] for d in (1.0, 0.994, 1.007)])
    k, n = data.shape; gm = data.mean()
    msw = ((data - data.mean(1, keepdims=True)) ** 2).sum() / (k * (n - 1))
    msb = n * ((data.mean(1) - gm) ** 2).sum() / (k - 1)
    sb2 = max(0.0, (msb - msw) / n); s_ip = np.sqrt(msw + sb2)
    return dict(rep_mean=rep.mean(), rep_sd=rep.std(ddof=1), rep_rsd=rep.std(ddof=1) / rep.mean() * 100,
                ip_mean=gm, ip_sd=s_ip, ip_rsd=s_ip / gm * 100, s_within=np.sqrt(msw), s_between=np.sqrt(sb2), days=data)

def recovery(rng, cal):
    rows = [dict(level=l, added=c, found=(f := measure(c, rng, cal)), recovery=f / c * 100)
            for l, c in [(80, 40.0), (100, 50.0), (120, 60.0)] for _ in range(3)]
    df = pd.DataFrame(rows); r = df.recovery; n = len(r)
    ci = stats.t.ppf(0.975, n - 1) * r.std(ddof=1) / np.sqrt(n)
    return df, dict(mean=r.mean(), sd=r.std(ddof=1), ci=ci, n=n)

def batches(rng, cal, u_pct):
    rows = []
    for name, true in [("Batch A", 50.0), ("Batch B", 49.3), ("Batch C", 45.2), ("Batch D", 47.8)]:
        res = [measure(true, rng, cal) for _ in range(2)]
        pct = np.mean(res) / NOMINAL * 100
        y, _ = chromatogram(true, rng); tb = process(y)[2]
        tot = sum(v["area"] for v in tb.values())
        if pct < SPEC[0] or pct > SPEC[1]: status = "OOS"
        elif pct - u_pct < SPEC[0] or pct + u_pct > SPEC[1]: status = "Pass, within uncertainty of limit"
        else: status = "Pass"
        rows.append({"batch": name, "result_pct": pct, "U_pct": u_pct, "imp_A_area_pct": tb["Impurity A"]["area"] / tot * 100,
                     "imp_B_area_pct": tb["Impurity B"]["area"] / tot * 100, "status": status})
    return pd.DataFrame(rows)

def run(seed=11):
    rng = np.random.default_rng(seed)
    y, base = chromatogram(NOMINAL, rng); bl, yc, table = process(y)
    levels = [5, 10, 25, 50, 75, 100]
    cx, ca = [], []
    for c in levels:
        for _ in range(3):
            cx.append(c); ca.append(process(chromatogram(c, rng)[0])[2]["Analyte"]["area"])
    cal = calibrate(cx, ca)
    noise_sd = float(yc[T > 7.5].std())
    cal["lod_sn"] = 3 * noise_sd / 1.0            # response = 1.0 mAU per ug/mL (peak height)
    back = pd.DataFrame({"conc": cal["x"], "found": (cal["y"] - cal["intercept"]) / cal["slope"]})
    back["acc_pct"] = back.found / back.conc * 100
    prec = precision(rng, cal); rec_df, rec = recovery(rng, cal)
    u_pct = 2 * prec["ip_rsd"]
    bt = batches(rng, cal, u_pct)
    rows = [("Linearity: R2", f"{cal['r2']:.5f}", ">= 0.999", cal["r2"] >= 0.999),
            ("Lack-of-fit test p", f"{cal['lof_p']:.3f}", "> 0.05", cal["lof_p"] > 0.05),
            ("Residual normality (Shapiro p)", f"{cal['shapiro_p']:.3f}", "> 0.05", cal["shapiro_p"] > 0.05),
            ("Repeatability RSD (n=6)", f"{prec['rep_rsd']:.2f} %", "<= 2.0 %", prec["rep_rsd"] <= 2.0),
            ("Intermediate precision RSD", f"{prec['ip_rsd']:.2f} %", "<= 3.0 %", prec["ip_rsd"] <= 3.0),
            ("Mean recovery (n=9)", f"{rec['mean']:.1f} %", "98.0-102.0 %", 98 <= rec["mean"] <= 102)]
    summary = pd.DataFrame(rows, columns=["parameter", "result", "criterion", "met"])
    return dict(example=dict(raw=y, baseline=bl, corrected=yc, table=table), cal=cal, back=back, prec=prec,
                rec_df=rec_df, rec=rec, batches=bt, summary=summary, noise_sd=noise_sd)

def make_figures(res, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ex = res["example"]
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 2.7))
    ax[0].plot(T, ex["raw"], lw=.8, label="raw signal"); ax[0].plot(T, ex["baseline"], "r--", lw=1.2, label="ALS baseline")
    ax[0].set(xlabel="Retention time (min)", ylabel="Signal (mAU)", title="(a) Raw chromatogram and baseline"); ax[0].legend(fontsize=7)
    ax[1].plot(T, ex["corrected"], "k", lw=.8)
    for n, p in ex["table"].items():
        ax[1].fill_between(T[p["lo"]:p["hi"] + 1], ex["corrected"][p["lo"]:p["hi"] + 1], alpha=.35)
        ax[1].annotate(f"{n}\n{p['rt']:.2f} min", (p["rt"], p["height"]), ha="center", va="bottom", fontsize=6.5)
    ax[1].set(xlabel="Retention time (min)", ylabel="Corrected signal (mAU)", title="(b) Corrected, integrated peaks", ylim=(-3, 62))
    fig.tight_layout(); fig.savefig(f"{out}/p1_chromatogram.png", dpi=200); plt.close(fig)
    cal = res["cal"]; x, y = cal["x"], cal["y"]; xs = np.linspace(0, x.max() * 1.05, 50)
    fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.5))
    ax[0].plot(x, y, "o", ms=4); ax[0].plot(xs, cal["intercept"] + cal["slope"] * xs, "r-", lw=1)
    ax[0].set(xlabel="Concentration (ug/mL)", ylabel="Peak area (mAU min)", title="(a) Calibration")
    ax[0].text(.05, .85, f"y = {cal['slope']:.4f}x + {cal['intercept']:.3f}\nR2 = {cal['r2']:.5f}", transform=ax[0].transAxes, fontsize=6.5)
    ax[1].axhline(0, color="grey", lw=.8); ax[1].plot(x, cal["residuals"], "o", ms=4)
    ax[1].set(xlabel="Concentration (ug/mL)", ylabel="Residual (mAU min)", title="(b) Residuals")
    ax[1].text(.05, .06, f"|res| vs conc: rho = {cal['hetero_rho']:.2f}", transform=ax[1].transAxes, fontsize=6.5)
    rd = res["rec_df"]; ax[2].axhspan(98, 102, color="green", alpha=.12)
    ax[2].plot(rd.level + np.tile([-1, 0, 1], 3), rd.recovery, "o", ms=4)
    ax[2].set(xlabel="Spike level (% of nominal)", ylabel="Recovery (%)", title="(c) Accuracy (recovery)", xticks=[80, 100, 120])
    fig.tight_layout(); fig.savefig(f"{out}/p1_validation.png", dpi=200); plt.close(fig)
