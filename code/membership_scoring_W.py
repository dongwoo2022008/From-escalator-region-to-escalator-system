"""Paper 3, Section 3.4 - W-corrected membership scoring (D8 convention).

Reconstructs and verifies the measurement-error correction used for annual
membership scoring. Specification (verified against the published
Appendix A5 statistics):

  W  = diagonal covariance matrix.
       Entry d = mean over the 229 regions of the within-region variance
       (ddof=0) of the STANDARDISED annual schedules z_it around the
       region's period mean, for dimension d.
       (Standardisation = the calibration StandardScaler stored in
        gmm_model.npz; the same Z-space in which the GMM was fitted.)

  Corrected posterior (manuscript Eq. 3):
       p_k(s_it) proportional to pi_k * N(z_it; mu_k, Sigma_k + W),
       Sigma_k diagonal.

  Period-level role label (D8): the role with the highest AVERAGE corrected
  membership over the window (not the most frequent annual argmax).

Verified reproductions (assertions below):
  mean max membership 0.76 / median 0.78 / >=0.80: 47% / <0.60: 51 regions
  boundary examples - Gyeongsan 0.339, Seogwipo 0.346, Yuseong 0.349,
  Gwacheon 0.447 (Appendix Table A5).

Inputs (same directory): panel_229_flows.csv, pop_229.csv, gmm_model.npz
Output: memberships_corrected.csv (panel_code, year, role0..role5)

Note: AGES contains the Korean age-band labels used as keys in the source
CSVs (10se-ihah = age 10 and under, ..., 70dae-isang = 70 and over).
"""
import csv
import numpy as np
from collections import defaultdict

AGES = ["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]

def build_Z():
    F, POP = {}, {}
    for r in csv.DictReader(open("panel_229_flows.csv", encoding="utf-8-sig")):
        F[(int(r["panel_code"]), int(r["year"]), r["age"])] = (int(r["in_ext"]), int(r["out_ext"]))
    for r in csv.DictReader(open("pop_229.csv", encoding="utf-8-sig")):
        POP[(int(r["panel_code"]), int(r["year"]), r["age"])] = float(r["population"])
    obs, X = [], []
    for c, y in sorted({(c, y) for (c, y, a) in F}):
        net, to, ok = [], [], True
        for a in AGES:
            fl = F.get((c, y, a)); p = POP.get((c, y, a))
            if fl is None or not p or p <= 0: ok = False; break
            net.append((fl[0]-fl[1])/p); to.append((fl[0]+fl[1])/p)
        if ok: obs.append((c, y)); X.append(net+to)
    X = np.array(X)
    m = np.load("gmm_model.npz")
    Z = (X - m["scaler_mean"]) / m["scaler_scale"]
    return obs, Z, m["means"], m["covs"], m["weights"]

def compute_W(obs, Z):
    by = defaultdict(list)
    for (c, y), z in zip(obs, Z): by[c].append(z)
    V = [np.array(v).var(axis=0, ddof=0) for v in by.values()]   # per-region, ddof=0
    return np.mean(V, axis=0)                                     # across-region average

def corrected_posteriors(obs, Z, mu, cov, wt, W):
    P = []
    for z in Z:
        ll = np.array([-0.5*np.sum((z-mu[k])**2/(cov[k]+W))
                       -0.5*np.sum(np.log(2*np.pi*(cov[k]+W)))
                       + np.log(wt[k]) for k in range(len(wt))])
        ll -= ll.max(); e = np.exp(ll); P.append(e/e.sum())
    return np.array(P)

def main():
    obs, Z, mu, cov, wt = build_Z()
    assert len(obs) == 4118, len(obs)
    W = compute_W(obs, Z)
    P = corrected_posteriors(obs, Z, mu, cov, wt, W)
    with open("memberships_corrected.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["panel_code","year"] + [f"role{j}" for j in range(P.shape[1])])
        for (c, y), p in zip(obs, P):
            w.writerow([c, y] + [f"{v:.4f}" for v in p])
    # --- verification against published Appendix A5 statistics ---
    by = defaultdict(list)
    for (c, y), p in zip(obs, P): by[c].append(p)
    avg = {c: np.mean(v, axis=0) for c, v in by.items()}
    mx = np.array([a.max() for a in avg.values()])
    assert round(mx.mean(), 2) == 0.76, mx.mean()
    assert round(np.median(mx), 2) == 0.78, np.median(mx)
    assert round((mx >= 0.80).mean()*100) == 47, (mx >= 0.80).mean()
    assert (mx < 0.60).sum() == 51, (mx < 0.60).sum()
    for code, val in [(47290, 0.339), (50130, 0.346), (30200, 0.349), (41290, 0.447)]:
        assert abs(avg[code].max() - val) < 0.0005, (code, avg[code].max())
    print("VERIFIED: A5 statistics and boundary examples reproduced.")
    print("W diag:", np.round(W, 3))

if __name__ == "__main__":
    main()
