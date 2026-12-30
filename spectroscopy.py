"""Project 2 - FTIR-style spectral preprocessing, peak assignment, PCA/classification and UV-Vis Beer-Lambert (synthetic)."""
import numpy as np
from scipy import sparse, stats
from scipy.sparse.linalg import spsolve
from scipy.signal import find_peaks, savgol_filter
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, confusion_matrix
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict, cross_val_score
from sklearn.pipeline import make_pipeline

WN = np.linspace(600, 3600, 1500)                       # wavenumber, cm-1
BANDS = {   # (centre cm-1, relative intensity, sigma cm-1): simplified literature-style band positions
 "Polyethylene": [(2917, 1.0, 12), (2849, 0.8, 10), (1465, 0.35, 8), (720, 0.5, 6)],
 "Polypropylene": [(2950, 0.9, 12), (2917, 0.7, 12), (2838, 0.5, 10), (1456, 0.4, 10), (1376, 0.45, 8), (1167, 0.2, 8), (998, 0.2, 6), (972, 0.2, 6)],
 "PET": [(1715, 1.0, 12), (1240, 0.7, 18), (1090, 0.65, 18), (1410, 0.2, 10), (725, 0.35, 10), (2960, 0.12, 20)],
 "Nylon 6": [(3300, 0.8, 30), (2935, 0.5, 16), (2865, 0.35, 14), (1640, 0.95, 16), (1540, 0.8, 16)]}
ASSIGN = [(3300, "N-H stretch (amide A)"), (2950, "CH3 asym. stretch"), (2935, "CH2 asym. stretch (polyamide)"),
          (2917, "CH2 asym. stretch"), (2849, "CH2 sym. stretch"), (2838, "CH3 / CH2 sym. stretch"), (1715, "C=O stretch (ester)"),
          (1640, "Amide I (C=O stretch)"), (1540, "Amide II (N-H bend, C-N stretch)"), (1465, "CH2 scissoring"),
          (1456, "CH2 / CH3 deformation"), (1376, "CH3 symmetric bend"), (1240, "C(=O)-O stretch (ester)"),
          (1090, "O-CH2 / C-O stretch (ester)"), (720, "CH2 rocking")]

def als_baseline(y, lam=1e8, p=0.001, n_iter=15):
    L = y.size; D = sparse.diags([1.0, -2.0, 1.0], [0, -1, -2], shape=(L, L - 2), format="csc")
    H = lam * (D @ D.T); w = np.ones(L)
    for _ in range(n_iter):
        z = spsolve((sparse.diags(w, format="csc") + H).tocsc(), w * y)
        w = p * (y > z) + (1 - p) * (y <= z)
    return z

def synth(bands, rng):
    y = np.zeros_like(WN)
    for c, a, s in bands: y += a * rng.normal(1, 0.05) * np.exp(-0.5 * ((WN - (c + rng.normal(0, 1.5))) / s) ** 2)
    y *= rng.lognormal(0, 0.15)
    u = (WN - 600) / 3000
    return y + rng.uniform(0.02, 0.15) + rng.normal(0.06, 0.03) * u + rng.normal(-0.05, 0.03) * u ** 2 + rng.normal(0, 0.01, WN.size)

def preprocess(y):
    return savgol_filter(y - als_baseline(y), 11, 3)

def snv(X): return (X - X.mean(1, keepdims=True)) / X.std(1, keepdims=True)

def detect_peaks(y, prom=0.08):
    yn = y / y.max(); idx, _ = find_peaks(yn, prominence=prom, distance=8)
    return WN[idx], yn[idx]

def assign(w):
    c = min(ASSIGN, key=lambda a: abs(a[0] - w))
    return c[1] if abs(c[0] - w) <= 14 else "unassigned (reference library needed)"

def uvvis(seed=3):
    rng = np.random.default_rng(seed); wl = np.arange(380.0, 701.0)
    conc = np.array([2, 4, 8, 12, 16, 20, 30, 40]) * 1e-6; eps, stray = 5.0e4, 0.005
    band = np.exp(-0.5 * ((wl - 520) / 28) ** 2) + 0.25 * np.exp(-0.5 * ((wl - 440) / 20) ** 2)
    A = np.array([-np.log10((10 ** (-eps * c * band) + stray) / (1 + stray)) + rng.normal(0, 0.002, wl.size) for c in conc])
    i = int(np.argmax(A[-1])); lam = wl[i]; a_max = A[:, i]
    lin = a_max <= 1.0; r = stats.linregress(conc[lin], a_max[lin]); t = stats.t.ppf(0.975, lin.sum() - 2)
    pred40 = r.intercept + r.slope * conc[-1]
    return dict(wl=wl, conc=conc, A=A, lam_max=lam, a_max=a_max, eps=r.slope, eps_ci=t * r.stderr, r2=r.rvalue ** 2,
                lin=lin, fit=r, dev40=(pred40 - a_max[-1]) / pred40 * 100)

def run(seed=5, n=30):
    rng = np.random.default_rng(seed); names = list(BANDS)
    X = np.array([synth(BANDS[k], rng) for k in names for _ in range(n)]); y = np.repeat(np.arange(len(names)), n)
    Xc = np.array([preprocess(s) for s in X]); Xs = snv(Xc)
    pca = PCA(n_components=6).fit(Xs); sc = pca.transform(Xs)
    km = KMeans(4, n_init=10, random_state=0).fit(sc[:, :3]); ari = adjusted_rand_score(y, km.labels_)
    clf = make_pipeline(PCA(5), LogisticRegression(max_iter=2000)); cv = StratifiedKFold(5, shuffle=True, random_state=0)
    accs = cross_val_score(clf, Xs, y, cv=cv); cm = confusion_matrix(y, cross_val_predict(clf, Xs, y, cv=cv))
    means = {k: Xc[y == i].mean(0) for i, k in enumerate(names)}
    peaks = {k: [(w, h, assign(w)) for w, h in zip(*detect_peaks(m))] for k, m in means.items()}
    return dict(names=names, X=X, Xc=Xc, y=y, scores=sc, ratio=pca.explained_variance_ratio_, loadings=pca.components_,
                ari=ari, acc=accs.mean(), acc_sd=accs.std(), cm=cm, means=means, peaks=peaks, uv=uvvis())

def make_figures(res, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    names = res["names"]; col = ["tab:blue", "tab:orange", "tab:green", "tab:red"]
    i = names.index("PET") * 30; raw = res["X"][i]; bl = als_baseline(raw)
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.0))
    ax[0].plot(WN, raw, lw=.8, label="raw (PET)"); ax[0].plot(WN, bl, "r--", lw=1.2, label="ALS baseline")
    ax[0].invert_xaxis(); ax[0].set(xlabel="Wavenumber (cm$^{-1}$)", ylabel="Absorbance (a.u.)", title="(a) Raw spectrum and baseline"); ax[0].legend(fontsize=7)
    for k, nm in enumerate(names):
        m = res["means"][nm] / res["means"][nm].max(); ax[1].plot(WN, m + 1.15 * k, color=col[k], lw=.9)
        ax[1].text(3580, 1.15 * k + .55, nm, fontsize=6.5, color=col[k])
        for w, h, _ in res["peaks"][nm][:4]: ax[1].text(w, h + 1.15 * k + .04, f"{w:.0f}", fontsize=5.5, ha="center")
    ax[1].invert_xaxis(); ax[1].set(xlabel="Wavenumber (cm$^{-1}$)", yticks=[], title="(b) Preprocessed class means, detected peaks", ylim=(-.1, 5.2))
    fig.tight_layout(); fig.savefig(f"{out}/p2_spectra.png", dpi=200); plt.close(fig)
    uv = res["uv"]; fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.5)); sc = res["scores"]
    for k, nm in enumerate(names): ax[0].scatter(sc[res["y"] == k, 0], sc[res["y"] == k, 1], s=9, color=col[k], label=nm)
    ax[0].set(xlabel=f"PC1 ({res['ratio'][0]*100:.0f} %)", ylabel=f"PC2 ({res['ratio'][1]*100:.0f} %)", title="(a) PCA scores"); ax[0].legend(fontsize=5.5)
    for j in (1, 3, 5, 7): ax[1].plot(uv["wl"], uv["A"][j], lw=.9, label=f"{uv['conc'][j]*1e6:.0f} uM")
    ax[1].set(xlabel="Wavelength (nm)", ylabel="Absorbance", title="(b) UV-Vis spectra"); ax[1].legend(fontsize=6)
    c = uv["conc"] * 1e6; ax[2].plot(c, uv["a_max"], "o", ms=4); xs = np.linspace(0, 42, 20)
    ax[2].plot(xs, uv["fit"].intercept + uv["fit"].slope * xs * 1e-6, "r--", lw=1)
    ax[2].set(xlabel="Concentration (uM)", ylabel=f"A at {uv['lam_max']:.0f} nm", title="(c) Beer-Lambert")
    fig.tight_layout(); fig.savefig(f"{out}/p2_pca_uvvis.png", dpi=200); plt.close(fig)
