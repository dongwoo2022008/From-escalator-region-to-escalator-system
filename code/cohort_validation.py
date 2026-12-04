"""
Stage 3 (aggregate benchmark): pseudo-cohort scan and placebo.
- Hypothesis: regions with net inflow of the 20s in year t show net outflow of the
  30s in year t+10 (the escalator's longitudinal signature).
- Test: within-region (demeaned) correlation across lags k=0..15. The escalator
  prediction is a minimum (most negative) near k=10.
- Placebo: is k=10 significantly lower than other lags (lag ranking)?
- Measure: MEI_age = (in_ext - out_ext) / (in_ext + out_ext); self-loops excluded.
  NOTE: this aggregate design is the benchmark that FAILS (common regional cycle);
  the microdata diagonal design (cohort_micro_boot.py) is the one reported in the paper.
"""
import csv, math
from collections import defaultdict

# Age-band labels as they appear in the source data (Korean): 20s = "20대", 30s = "30대", etc.
AGE_20S = "20대"; AGE_30S = "30대"; AGE_40S = "40대"

P = defaultdict(dict)  # (code, age) -> {year: mei}
for r in csv.DictReader(open("panel_229_flows.csv", encoding="utf-8-sig")):
    i, o = int(r["in_ext"]), int(r["out_ext"])
    if i + o > 0:
        P[(int(r["panel_code"]), r["age"])][int(r["year"])] = (i - o) / (i + o)

YEARS = range(2006, 2026)
def lag_corr(age_x, age_y, k):
    """Within-region demeaned correlation: x=MEI_{age_x}(t), y=MEI_{age_y}(t+k)."""
    pairs = defaultdict(list)
    for (c, a), s in P.items():
        if a != age_x: continue
        sy = P.get((c, age_y), {})
        for t in YEARS:
            if t in s and t + k in sy:
                pairs[c].append((s[t], sy[t + k]))
    xs, ys = [], []
    for c, lst in pairs.items():
        if len(lst) < 3: continue
        mx = sum(p[0] for p in lst) / len(lst)
        my = sum(p[1] for p in lst) / len(lst)
        for x, y in lst:
            xs.append(x - mx); ys.append(y - my)
    sx = math.sqrt(sum(v*v for v in xs)); sy_ = math.sqrt(sum(v*v for v in ys))
    r = sum(a*b for a, b in zip(xs, ys)) / (sx * sy_) if sx > 0 and sy_ > 0 else float("nan")
    return r, len(xs)

print("Lag scan: corr[ MEI20(t), MEI30(t+k) ] (within-region demeaned, all 229 regions)")
print(f"{'k':>3}{'r':>9}{'n':>8}")
res = {}
for k in range(0, 16):
    r, n = lag_corr(AGE_20S, AGE_30S, k)
    res[k] = r
    print(f"{k:>3}{r:>+9.3f}{n:>8,}")
mink = min(res, key=lambda k: res[k])
print(f"\nminimum lag: k={mink} (r={res[mink]:+.3f}) - prediction k=10, verdict: {'support' if 8<=mink<=12 else 'reject/review'}")

print("\nAuxiliary: corr[ MEI30(t), MEI40(t+k) ] (second cohort pair)")
for k in [0, 5, 10, 15]:
    r, n = lag_corr(AGE_30S, AGE_40S, k)
    print(f"  k={k:>2}: r={r:+.3f} (n={n:,})")
