"""
Stage 3 (reported design): diagonal-minus-placebo difference with region-cluster
bootstrap confidence intervals, computed on the single-age microdata panel.

  diagonal(a,k)  correlates x(i,t,a) with x(i,t+k,a+k)  -> same birth cohort, k years on
  placebo(a,k)   correlates x(i,t,a) with x(i,t+k,a)    -> same region/lag/age, other cohort
  Delta(a,k) = corr_diagonal - corr_placebo   (equation 4 in the paper)

Common regional conditions enter both terms identically, so Delta isolates
cohort-specific behaviour. x is net inflow scaled by the region mean gross flow,
demeaned within region. Regions with mean annual gross flow < 500 are excluded.

Usage:
  python cohort_micro_boot.py            arrival ages 25 and 28, horizons 3/5/7/10, B = 400 (Figure 4, Table A5)
  python cohort_micro_boot.py --grid     arrival ages 20-40 at the five-year horizon, B = 250 (Table A5 note)
  python cohort_micro_boot.py --surface  arrival ages 20-40 x horizons 1-15, point estimates (Figure A5)
Input: mdis_age_panel.csv (build_mdis_panel.py)
"""
import csv, sys, numpy as np
from collections import defaultdict
X={}; G=defaultdict(float)
for r in csv.DictReader(open("mdis_age_panel.csv",encoding="utf-8-sig")):
    c,y,a=int(r["panel_code"]),int(r["year"]),int(r["age"])
    i,o=int(r["in_ext"]),int(r["out_ext"])
    X[(c,y,a)]=i-o; G[c]+=i+o
codes=[c for c in sorted(G) if G[c]/25>=500]
scale={c:G[c]/25 for c in codes}
def pairs(a_from,k,diag):
    per={}
    for c in codes:
        s=scale[c]; lst=[]
        for t in range(2001,2026-k):
            a2=a_from+k if diag else a_from
            v1=X.get((c,t,a_from)); v2=X.get((c,t+k,a2))
            if v1 is None or v2 is None: continue
            lst.append((v1/s,v2/s))
        if len(lst)>=3:
            m1=sum(p[0] for p in lst)/len(lst); m2=sum(p[1] for p in lst)/len(lst)
            per[c]=np.array([(x-m1,y-m2) for x,y in lst])
    return per
def rr(per,idx):
    xs=np.concatenate([per[c][:,0] for c in idx if c in per])
    ys=np.concatenate([per[c][:,1] for c in idx if c in per])
    return float(xs@ys/(np.linalg.norm(xs)*np.linalg.norm(ys)))
rng=np.random.default_rng(20260716)
def delta(a,k,B):
    pd_=pairs(a,k,True); pp=pairs(a,k,False)
    common=[c for c in codes if c in pd_ and c in pp]
    obs=rr(pd_,common)-rr(pp,common)
    if not B: return obs,None,None
    bs=[]
    for b in range(B):
        idx=rng.choice(common,len(common),replace=True)
        bs.append(rr(pd_,idx)-rr(pp,idx))
    lo,hi=np.percentile(bs,[2.5,97.5]); return obs,lo,hi
if "--surface" in sys.argv:
    with open("cohort_surface.csv","w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(["arrival_age","k","delta"])
        for a in range(20,41):
            for k in range(1,16): w.writerow([a,k,round(delta(a,k,0)[0],4)])
    print("wrote cohort_surface.csv"); sys.exit(0)
GRID="--grid" in sys.argv
print(f"{'a':>4}{'k':>4}{'diff':>9}{'95% CI':>20}{'sig':>5}")
for a,k,B in ([(a,5,250) for a in range(20,41)] if GRID else [(a,k,400) for a in [25,28] for k in [3,5,7,10]]):
    obs,lo,hi=delta(a,k,B)
    print(f"{a:>4}{k:>4}{obs:>+9.3f}   [{lo:+.3f}, {hi:+.3f}]{'  *' if hi<0 or lo>0 else ''}")
