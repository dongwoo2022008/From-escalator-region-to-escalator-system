"""Is the inter-role pattern implied by role marginals? Compare observed net flows with quasi-independence (marginal-only) expectation."""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np, pandas as pd
z=np.load("flows_roles.npz"); F=z["F"]; SH=["ESC","LAND","RECEP","SUPP","GRAD","ANCH"]; EN=["0-9","10s","20s","30s","40s","50s","60s","70+"]
# IPF with structural-zero-free 6x6 table per age reproducing row/col marginals of observed (incl. diagonal) -> independence fit
def indep(M): return np.outer(M.sum(1),M.sum(0))/M.sum()
rows=[]
for a in range(8):
    Ex=indep(F[a]); No=F[a]-F[a].T; Ne=Ex-Ex.T
    for r in range(6):
        for s in range(r+1,6): rows.append((EN[a],SH[r],SH[s],No[r,s],Ne[r,s],No[r,s]-Ne[r,s]))
D=pd.DataFrame(rows,columns=["age","r","s","net_obs","net_marg","excess"])
print("corr(observed net, marginal-implied net) over 120 pair-age cells: %.3f"%np.corrcoef(D.net_obs,D.net_marg)[0,1])
print("share of |net| not implied by marginals: %.3f"%(D.excess.abs().sum()/D.net_obs.abs().sum()))
for a in ["20s","30s","50s"]:
    d=D[D.age==a]; 
    print(f"\nage {a}: net r->s observed vs marginal-implied (persons/yr)"); print(d.round(0).to_string(index=False))
D.to_csv("tableX_net_vs_marginal.csv",index=False)
# ratio observed/expected gross (affinity) for 20s into ESC and 30s out of ESC
for a,lab in [(2,"20s"),(3,"30s"),(5,"50s")]:
    print(lab,"gross obs/exp:\n",pd.DataFrame(F[a]/indep(F[a]),index=SH,columns=SH).round(2))
