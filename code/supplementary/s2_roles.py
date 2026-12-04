"""Recalibrate role space on the published period-mean schedules (K=6, diag, seed), score annual obs with W; verify."""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import pandas as pd, numpy as np
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import StandardScaler
SEED=20260716
pub=pd.read_csv(REPO+"/data/schedules_229_periodmean_en.csv").set_index("panel_code").sort_index()
ra=pd.read_csv(REPO+"/data/role_assignment_229.csv").set_index("panel_code")
sc=StandardScaler().fit(pub.values); Zm=sc.transform(pub.values)
g=GaussianMixture(6,covariance_type="diag",n_init=10,random_state=SEED).fit(Zm)
W_=pd.read_pickle("sched_annual.pkl"); Z=sc.transform(W_.values)
codes=W_.index.get_level_values(0).values; years=W_.index.get_level_values(1).values
Wd=np.mean([Z[codes==c].var(axis=0) for c in np.unique(codes)],axis=0)
def post(Z,W):
    ll=np.stack([-0.5*((Z-g.means_[k])**2/(g.covariances_[k]+W)).sum(1)-0.5*np.log(2*np.pi*(g.covariances_[k]+W)).sum()+np.log(g.weights_[k]) for k in range(6)],1)
    ll-=ll.max(1,keepdims=True); e=np.exp(ll); return e/e.sum(1,keepdims=True)
P=post(Z,Wd)
mem=pd.DataFrame(P,index=W_.index,columns=[f"c{k}" for k in range(6)])
avg=mem.groupby("panel_code").mean(); modal=avg.values.argmax(1)
# name components by majority published role
lab=pd.crosstab(modal,ra.loc[avg.index,"role"]); print(lab)
name={k:lab.loc[k].idxmax() for k in lab.index}; assert len(set(name.values()))==6,name
agree=(pd.Series(modal,index=avg.index).map(name)==ra.loc[avg.index,"role"]).mean()
mx=avg.max(1)
print(f"modal agreement with published: {agree:.4f} ({int(round(agree*len(avg)))}/{len(avg)})")
print(f"mean max {mx.mean():.3f} (pub 0.76) | median {mx.median():.3f} (0.78) | >=.80 {100*(mx>=.8).mean():.0f}% (47) | <.60 {(mx<.6).sum()} (51)")
for c,v in [(47290,0.339),(50130,0.346),(30200,0.349),(41290,0.447)]: print(c,round(mx[c],3),"pub",v)
d=(mx-ra.loc[avg.index,"mean_membership"]).abs(); print("max |mean_membership diff|",d.max().round(4),"median",d.median().round(4))
mem.columns=[name[k] for k in range(6)]
mem.to_pickle("mem_corrected.pkl")
np.savez("gmm.npz",means=g.means_,covs=g.covariances_,weights=g.weights_,sm=sc.mean_,ss=sc.scale_,W=Wd,names=np.array([name[k] for k in range(6)]))
# transitions early/late
def mod(y0,y1):
    s=mem[(mem.index.get_level_values(1)>=y0)&(mem.index.get_level_values(1)<=y1)].groupby("panel_code").mean(); return s.idxmax(1)
e,l=mod(2008,2011),mod(2022,2025); idx=e.index.intersection(l.index)
T=pd.crosstab(e[idx],l[idx]); print(T); print("changed",(e[idx]!=l[idx]).sum(),"/",len(idx),"(pub 105/228)")
LOW=["Supplier-return","Gradual outflow","Low-mobility anchor"]
into=((~e[idx].isin(LOW))&(l[idx].isin(LOW))).sum(); out=((e[idx].isin(LOW))&(~l[idx].isin(LOW))).sum(); print("net into low-mobility",into-out,"(pub +43)")
m=mem.groupby(level=1).mean(); print(m.loc[[2008,2009,2010,2011,2022,2023,2024,2025]].round(3))
print("early/late means:\n",pd.concat([m.loc[2008:2011].mean(),m.loc[2022:2025].mean()],axis=1).round(3))
seoul=[c for c in avg.index if 11000<c<12000]; ms=mem[mem.index.get_level_values(0).isin(seoul)].groupby(level=1)["Escalator"].mean()
print("Seoul esc:",ms.loc[2008:2011].round(2).tolist(),ms.loc[2022:2025].round(2).tolist(),"(pub .62-.69 -> .27-.39)")
