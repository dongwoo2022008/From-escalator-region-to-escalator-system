"""
Stage 2: functional-role measurement pipeline (standard specification).

Specification:
  - Within-municipality moves are excluded on the 229 geography.
  - Flows cover 2006-2025; rates and memberships cover 2008-2025, because the
    population denominators begin in 2008 (4,118 region-years; Sejong from 2012).
  - Feature = [net rate x8, turnover rate x8] = 16-vector, where
    net(a) = (in-out)/P and turnover(a) = (in+out)/P for age band a.
  - The role space is calibrated ONCE on the 229 period-mean profiles with a
    diagonal-covariance GMM, then every region-year is scored against the fixed
    space to obtain membership probabilities. Pooling region-year rows for
    calibration induces pseudo-replication (about 18 serially dependent rows per
    region) and makes likelihood criteria over-select; region means with
    diagonal covariance recover the true K in the synthetic self-test below
    (three seeds; ARI 0.97-0.98 on region means, 0.92-0.95 on annual rows).
    Period-wise refitting is reserved for the robustness analysis
    (code/supplementary/r1_robustness.py).

Usage:
  python gmm_pipeline.py --selftest
  python gmm_pipeline.py --fit pop_229.csv   # pop columns: panel_code,year,age,population
"""
import sys, csv
import numpy as np
from collections import defaultdict

# Age-band labels exactly as they appear in the source data files (Korean).
AGES = ["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]  # <=9, 10s, 20s, ... 70+
SEED = 20260716
K_RANGE = range(3, 9)
K_FIXED = 6  # fixed by the selection protocol (stability, minimum component size of ten, correspondence with archetypes; Appendix A3).
             # BIC is not usable on these data (monotone to the search boundary).
COV = "diag"

def load_flows(path="panel_229_flows.csv"):
    F = {}
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        F[(int(r["panel_code"]), int(r["year"]), r["age"])] = (int(r["in_ext"]), int(r["out_ext"]))
    return F

def build_X(F, POP):
    """16-vector [net rate x8, turnover rate x8] = [(in-out)/P, (in+out)/P]."""
    obs, X = [], []
    for c, y in sorted({(c, y) for (c, y, a) in F}):
        net, to, ok = [], [], True
        for a in AGES:
            fl = F.get((c, y, a)); p = POP.get((c, y, a))
            if fl is None or not p or p <= 0: ok = False; break
            net.append((fl[0]-fl[1])/p); to.append((fl[0]+fl[1])/p)
        if ok: obs.append((c, y)); X.append(net+to)
    return obs, np.array(X)

def region_means(obs, X):
    by = defaultdict(list)
    for (c, y), x in zip(obs, X): by[c].append(x)
    codes = sorted(by)
    return codes, np.array([np.mean(by[c], axis=0) for c in codes])

def fit(Xm):
    from sklearn.mixture import GaussianMixture
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler().fit(Xm)
    Z = sc.transform(Xm)
    best, bics = None, {}
    for K in K_RANGE:
        g = GaussianMixture(K, covariance_type=COV, n_init=10, random_state=SEED).fit(Z)
        bics[K] = g.bic(Z)
        if best is None or bics[K] < bics[best[0]]: best = (K, g)
    return sc, best[1], bics

def selftest():
    """Synthetic recovery: 5 archetypes, region means + diagonal GMM should recover K=5."""
    from sklearn.metrics import adjusted_rand_score
    proto = {
      "escalator": ([2,6,14,6,4,3,2,2],   [3,3,9,12,7,5,3,3]),
      "core":      ([5,6,9,8,7,4,3,3],    [4,5,9,8,6,5,4,3]),
      "landing":   ([12,9,11,13,10,8,6,5],[6,5,7,7,6,5,4,3]),
      "supplier":  ([2,3,4,3,3,4,4,3],    [3,4,9,5,3,3,3,4]),
      "stable":    ([4,4,6,5,4,3,3,3],    [4,4,6,5,4,4,3,3]),
    }
    for seed in [SEED, SEED+1, SEED+2]:
        rng = np.random.default_rng(seed)
        Xy, lab_y, Xm, lab_r = [], [], [], []
        for i, nm in enumerate(proto):
            mu = np.array(proto[nm][0] + proto[nm][1], float)
            for r in range(46):
                base = mu * rng.lognormal(0, 0.25, 16)
                rows = [base * rng.lognormal(0, 0.15, 16) for _ in range(20)]
                Xm.append(np.mean(rows, axis=0)); lab_r.append(i)
                Xy += rows; lab_y += [i]*20
        Xm, Xy, lab_r, lab_y = map(np.array, (Xm, Xy, lab_r, lab_y))
        sc, g, bics = fit(Xm)
        K = g.n_components
        ar = adjusted_rand_score(lab_r, g.predict(sc.transform(Xm)))
        ay = adjusted_rand_score(lab_y, g.predict(sc.transform(Xy)))
        print(f"seed={seed%100}: K={K} ARI(region)={ar:.3f} ARI(year)={ay:.3f}")
        assert K == 5 and ar > 0.9 and ay > 0.85
    print("SELFTEST PASS (3 seeds)")

def fit_real(pop_path):
    POP = {}
    for r in csv.DictReader(open(pop_path, encoding="utf-8-sig")):
        POP[(int(r["panel_code"]), int(r["year"]), r["age"])] = float(r["population"])
    F = load_flows()
    obs, X = build_X(F, POP)
    assert (X[:, 8:] <= 1.5).all() and (abs(X[:, :8]) <= 1.0).all(), "implausible rate cell - check denominators"
    exp = 228*4 + 229*14   # 2008-2011 without Sejong, 2012-2025 with it
    print(f"observations {len(obs):,} / expected {exp:,}")
    assert len(obs) == exp
    codes, Xm = region_means(obs, X)
    from sklearn.mixture import GaussianMixture
    from sklearn.preprocessing import StandardScaler
    sc = StandardScaler().fit(Xm)
    g = GaussianMixture(K_FIXED, covariance_type=COV, n_init=10, random_state=SEED).fit(sc.transform(Xm))
    print(f"K={K_FIXED} (fixed by the selection protocol) calibrated")
    P = g.predict_proba(sc.transform(X))
    with open("memberships.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["panel_code","year"] + [f"role{j}" for j in range(g.n_components)])
        for (c, y), p in zip(obs, P):
            w.writerow([c, y] + [f"{v:.4f}" for v in p])
    np.savez("gmm_model.npz", means=g.means_, covs=g.covariances_, weights=g.weights_,
             scaler_mean=sc.mean_, scaler_scale=sc.scale_)
    print("wrote memberships.csv + gmm_model.npz")

if __name__ == "__main__":
    if "--selftest" in sys.argv: selftest()
    elif "--fit" in sys.argv: fit_real(sys.argv[sys.argv.index("--fit")+1])
    else: print(__doc__)
