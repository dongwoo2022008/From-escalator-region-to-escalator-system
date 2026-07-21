"""
Stage 4: reconfiguration inference - within-region permutation test + BH-FDR.

Null hypothesis: no reconfiguration - shuffling the order of years within each
region (destroying temporal structure) yields the same transitions.
Observed statistics: (1) number of regions changing modal role; (2) per-type
transition-cell counts; (3) directional deceleration (net movement into the
low-mobility role group). Modal role (decision D8) = argmax of window-averaged
corrected membership.

Input: memberships.csv (panel_code, year, role0..roleK-1). The set of low-mobility
roles is configured by column index in LOW_MOBILITY_IDX below (edit to match the
named role ordering of your membership file).
"""
import csv, numpy as np
from collections import defaultdict

P=defaultdict(dict); hdr=None
for r in csv.reader(open("memberships.csv",encoding="utf-8-sig")):
    if hdr is None: hdr=r; ROLES=[h for h in r[2:]]; continue
    P[int(r[0])][int(r[1])]=np.array([float(x) for x in r[2:]])
codes=sorted(P); K=len(ROLES)
E=(2008,2011); L=(2022,2025)

# Low-mobility role indices (supplier-return, gradual outflow, low-mobility anchor).
# Set to match the column order of your membership file's named roles.
LOW_MOBILITY_IDX=[i for i,r in enumerate(ROLES)
                  if r in ("완만유출형","안정저이동형","공급·회귀형")]

def modal(mem, years):
    ps=[mem[y] for y in years if y in mem]
    return int(np.mean(ps,axis=0).argmax()) if ps else None
def stats(assign_years):
    Tm=np.zeros((K,K),int)
    for c in codes:
        ys=assign_years[c]
        e=modal(P[c],[ys[i] for i,y in enumerate(sorted(P[c])) if E[0]<=y<=E[1]])
        l=modal(P[c],[ys[i] for i,y in enumerate(sorted(P[c])) if L[0]<=y<=L[1]])
        if e is not None and l is not None: Tm[e,l]+=1
    return Tm
ident={c: sorted(P[c]) for c in codes}
T_obs=stats(ident)
n_trans_obs=T_obs.sum()-np.trace(T_obs)
def decel(T):
    into=sum(T[i,j] for i in range(K) for j in LOW_MOBILITY_IDX if i not in LOW_MOBILITY_IDX)
    outof=sum(T[i,j] for i in LOW_MOBILITY_IDX for j in range(K) if j not in LOW_MOBILITY_IDX)
    return into-outof
d_obs=decel(T_obs)
rng=np.random.default_rng(20260716)
B=1000
n_null=np.zeros(B,int); d_null=np.zeros(B,int); cell_null=np.zeros((B,K,K),int)
for b in range(B):
    shuf={c: list(rng.permutation(sorted(P[c]))) for c in codes}
    Tb=stats(shuf)
    n_null[b]=Tb.sum()-np.trace(Tb); d_null[b]=decel(Tb); cell_null[b]=Tb
p_total=float(np.mean(n_null>=n_trans_obs))
p_decel=float(np.mean(np.abs(d_null)>=abs(d_obs)))
print(f"observed transitions {n_trans_obs}/{T_obs.sum()} | null mean {n_null.mean():.1f} (95% {np.percentile(n_null,2.5):.0f}-{np.percentile(n_null,97.5):.0f}) | p={p_total:.4f}")
print(f"deceleration (net into low-mobility) observed {d_obs:+d} | null mean {d_null.mean():+.1f} | p={p_decel:.4f}")
cells=[(i,j) for i in range(K) for j in range(K) if i!=j and T_obs[i,j]>0]
ps=[]
for i,j in cells:
    ps.append((float(np.mean(cell_null[:,i,j]>=T_obs[i,j])), i,j))
ps.sort()
m=len(ps)
print(f"\nper-type transitions (observed>0: {m} cells), BH-FDR 5%:")
thr=0
for rank,(p,i,j) in enumerate(ps,1):
    if p<=0.05*rank/m: thr=rank
sig=ps[:thr]
for p,i,j in ps:
    mark="*" if (p,i,j) in sig else " "
    print(f" {mark} {ROLES[i]}->{ROLES[j]}: {T_obs[i,j]:3d} (null {cell_null[:,i,j].mean():5.1f}, p={p:.4f})")
print(f"\nFDR 5% significant cells: {thr}/{m}")
