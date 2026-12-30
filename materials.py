"""Project 5 - Predictive materials analytics on synthetic property data with overlapping classes and a shifted external set."""
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold, cross_val_score, cross_val_predict, train_test_split
from sklearn.metrics import confusion_matrix, accuracy_score, f1_score
from sklearn.inspection import permutation_importance
from sklearn.covariance import MinCovDet
from scipy.stats import chi2

PROPS = ["density", "modulus_GPa", "strength_MPa", "hardness_HV", "conductivity_WmK"]
SPEC = {  # class: {property: (median, log-sigma)}  illustrative orders of magnitude, not a real database
 "polymer": dict(density=(1.2, .15), modulus_GPa=(2.5, .7), strength_MPa=(60, .5), hardness_HV=(15, .5), conductivity_WmK=(.25, .4)),
 "alloy": dict(density=(6.0, .4), modulus_GPa=(150, .4), strength_MPa=(600, .7), hardness_HV=(200, .8), conductivity_WmK=(50, .9)),
 "ceramic": dict(density=(3.8, .3), modulus_GPa=(300, .3), strength_MPa=(300, .6), hardness_HV=(1400, .6), conductivity_WmK=(20, 1.0)),
 "composite": dict(density=(1.8, .2), modulus_GPa=(60, .7), strength_MPa=(700, .6), hardness_HV=(35, .6), conductivity_WmK=(3, 1.0))}
CLASSES = list(SPEC)

def make_data(n=100, seed=1, shift=False):
    rng = np.random.default_rng(seed); rows = []
    for c in CLASSES:
        z = rng.normal(size=n)                                     # shared stiffness/hardness latent factor
        d = {}
        for p in PROPS:
            med, s = SPEC[c][p]
            if shift and p == "modulus_GPa": med *= 1.08
            if shift and p == "hardness_HV": med *= 0.90
            if shift and p == "strength_MPa": s *= 1.3
            rho = 0.5 if p in ("modulus_GPa", "strength_MPa", "hardness_HV") else 0.0
            d[p] = med * np.exp(s * (rho * z + np.sqrt(1 - rho ** 2) * rng.normal(size=n)))
        d["cls"] = c; rows.append(pd.DataFrame(d))
    return pd.concat(rows, ignore_index=True)

def inject_anomalies(df, k=12, seed=9):
    rng = np.random.default_rng(seed); df = df.copy(); df["anomaly"] = False
    for i in rng.choice(len(df), k, replace=False):
        p = rng.choice(["modulus_GPa", "strength_MPa", "hardness_HV"]); df.loc[i, p] *= rng.choice([10.0, 0.1]); df.loc[i, "anomaly"] = True
    return df

def feats(df): return np.log10(df[PROPS])

def anomaly_scores(df, contamination):
    flag = pd.Series(False, index=df.index)
    for c, g in df.groupby("cls"):
        X = feats(g); m = IsolationForest(contamination=contamination, random_state=0, n_estimators=300).fit(X)
        flag[g.index] = m.predict(X) == -1
    return flag

def mahalanobis_flags(df, alpha=0.99):
    flag = pd.Series(False, index=df.index)
    for c, g in df.groupby("cls"):
        X = feats(g); d2 = MinCovDet(random_state=0).fit(X).mahalanobis(X); flag[g.index] = d2 > chi2.ppf(alpha, X.shape[1])
    return flag

def run(seed=1):
    tr = make_data(100, seed); ext = make_data(40, seed + 100, shift=True)
    X, y = feats(tr), tr.cls; Xe, ye = feats(ext), ext.cls
    rf = RandomForestClassifier(300, random_state=0, n_jobs=1)
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=3, random_state=0)
    accs = cross_val_score(rf, X, y, cv=cv); f1 = cross_val_score(rf, X, y, cv=cv, scoring="f1_macro")
    lr = cross_val_score(make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), X, y, cv=cv)
    dummy = cross_val_score(DummyClassifier(strategy="most_frequent"), X, y, cv=cv)
    cm_cv = confusion_matrix(y, cross_val_predict(rf, X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0)), labels=CLASSES)
    rf.fit(X, y); pe = rf.predict(Xe); cm_ext = confusion_matrix(ye, pe, labels=CLASSES)
    Xa, Xb, ya, yb = train_test_split(X, y, test_size=.25, stratify=y, random_state=0)
    perm = permutation_importance(RandomForestClassifier(300, random_state=0).fit(Xa, ya), Xb, yb, n_repeats=20, random_state=0)
    imp = pd.Series(perm.importances_mean, index=PROPS).sort_values()
    an = inject_anomalies(tr); flag = anomaly_scores(an, contamination=0.03); t = an.anomaly
    prec_if = (flag & t).sum() / max(flag.sum(), 1); rec_if = (flag & t).sum() / t.sum()
    fm = mahalanobis_flags(an); prec = (fm & t).sum() / max(fm.sum(), 1); rec = (fm & t).sum() / t.sum(); flag = fm
    return dict(train=tr, ext=ext, acc=accs.mean(), acc_sd=accs.std(), f1=f1.mean(), lr_acc=lr.mean(), dummy=dummy.mean(),
                ext_acc=accuracy_score(ye, pe), ext_f1=f1_score(ye, pe, average="macro"), cm_cv=cm_cv, cm_ext=cm_ext, imp=imp,
                corr=tr[PROPS].corr(method="spearman"), anomalies=an, flag=flag, prec=prec, rec=rec, prec_if=prec_if, rec_if=rec_if,
                counts=tr.cls.value_counts().to_dict(), summary=tr.groupby("cls")[PROPS].median())

def make_figures(res, out):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    col = dict(zip(CLASSES, ["tab:blue", "tab:red", "tab:green", "tab:orange"])); an = res["anomalies"]
    fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.7))
    for c in CLASSES:
        g = an[an.cls == c]; ax[0].scatter(g.density, g.modulus_GPa, s=7, color=col[c], alpha=.6, label=c)
    f = an[res["flag"]]; ax[0].scatter(f.density, f.modulus_GPa, s=40, facecolors="none", edgecolors="k", lw=.7, label="flagged (robust Mahalanobis)")
    ax[0].set(xscale="log", yscale="log", xlabel="Density (g/cm$^3$)", ylabel="Modulus (GPa)", title="(a) Ashby-style map"); ax[0].legend(fontsize=5.5)
    im = ax[1].imshow(res["corr"].values, cmap="RdBu_r", vmin=-1, vmax=1); lab = ["dens", "E", "UTS", "HV", "k"]
    ax[1].set(xticks=range(5), yticks=range(5), xticklabels=lab, yticklabels=lab, title="(b) Spearman correlation")
    for i in range(5):
        for j in range(5): ax[1].text(j, i, f"{res['corr'].values[i, j]:.1f}", ha="center", va="center", fontsize=6)
    res["imp"].plot.barh(ax=ax[2]); ax[2].set(xlabel="Permutation importance", title="(c) Feature importance"); ax[2].set_yticklabels(["k", "dens", "HV", "UTS", "E"][::-1] if False else res["imp"].index, fontsize=6)
    fig.tight_layout(); fig.savefig(f"{out}/p5_overview.png", dpi=200); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(7.4, 3.0))
    for a, cm, ttl in [(ax[0], res["cm_cv"], f"(a) Cross-validated (acc {res['acc']:.2f})"), (ax[1], res["cm_ext"], f"(b) External shifted set (acc {res['ext_acc']:.2f})")]:
        a.imshow(cm, cmap="Blues"); a.set(xticks=range(4), yticks=range(4), xticklabels=CLASSES, yticklabels=CLASSES, xlabel="Predicted", ylabel="True", title=ttl)
        a.tick_params(labelsize=6)
        for i in range(4):
            for j in range(4): a.text(j, i, cm[i, j], ha="center", va="center", fontsize=7, color="w" if cm[i, j] > cm.max() / 2 else "k")
    fig.tight_layout(); fig.savefig(f"{out}/p5_confusion.png", dpi=200); plt.close(fig)
