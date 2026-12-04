"""Robustness checks behind Appendix A2-A4: alternative features and algorithms, sub-period recalibration,
alternative denominators, diagnostics for the number of roles, and a connectivity-based partition.
Inputs: panel_229_flows.csv (stage 1A), data/pop_229.csv, od229_ext.parquet (s1_build.py). Outputs: robustness_summary.csv, FigA3.png"""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
from sklearn.mixture import GaussianMixture
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import adjusted_rand_score as ari
SEED=20260716; AG=["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]; out=[]
def rec(block,item,value): out.append(dict(block=block,item=item,value=value)); print(f"{block:28s} {item:42s} {value}")
pan=pd.read_csv("panel_229_flows.csv",encoding="utf-8-sig"); pop=pd.read_csv(REPO+"/data/pop_229.csv",encoding="utf-8-sig")
m=pan.merge(pop,on=["panel_code","year","age"]); m=m[m.population>0]
def wide(df,cols,years=None):
    d=df if years is None else df[df.year.between(*years)]
    W=d.pivot_table(index=["panel_code","year"],columns="age",values=cols).dropna()
    W=W[[(c,a) for c in cols for a in AG]]; return W.groupby(level=0).mean()
def feats(df,kind="ref",years=None,selfm=False):
    d=df.copy(); i=d.in_ext+(d.self_flow if selfm else 0); o=d.out_ext+(d.self_flow if selfm else 0)
    if kind=="ref": d["a"]=(i-o)/d.population; d["b"]=(i+o)/d.population; c=["a","b"]
    elif kind=="inout": d["a"]=i/d.population; d["b"]=o/d.population; c=["a","b"]
    return wide(d,c,years)
def gmm(X,K=6,seed=SEED): Z=StandardScaler().fit_transform(X); g=GaussianMixture(K,covariance_type="diag",n_init=10,random_state=seed).fit(Z); return g,Z
X0=feats(m); g0,Z0=gmm(X0.values); ref=pd.Series(g0.predict(Z0),index=X0.index)
ra=pd.read_csv(REPO+"/data/role_assignment_229.csv").set_index("panel_code").role
rec("reference","ARI calibration partition vs modal roles",round(ari(ref,ra.loc[ref.index]),3))
# --- A2
for lab,kw in [("unrotated in/out rates",dict(kind="inout")),("within-municipality moves included",dict(selfm=True))]:
    X=feats(m,**kw); g,Z=gmm(X.values); rec("A2 alternative features",lab,round(ari(ref.loc[X.index],g.predict(Z)),3))
Xr=pd.DataFrame(X0.values[:,:8]/X0.values[:,8:],index=X0.index); g,Z=gmm(Xr.values); rec("A2 alternative features","net/turnover ratio of period means",round(ari(ref,g.predict(Z)),3))
km=KMeans(6,n_init=10,random_state=SEED).fit(Z0); rec("A2 algorithm","k-means on reference features",round(ari(ref,km.labels_),3))
from scipy.optimize import linear_sum_assignment as lsa
sc0=StandardScaler().fit(X0.values); names={k:ra.loc[ref[ref==k].index].value_counts().index[0] for k in range(6)}
for y in [(2008,2013),(2014,2019),(2020,2025)]:
    X=feats(m,years=y); sc=StandardScaler().fit(X.values); Z=sc.transform(X.values); g=GaussianMixture(6,covariance_type="diag",n_init=10,random_state=SEED).fit(Z)
    # component means of the sub-period fit, expressed in the reference standardisation, matched one-to-one to the reference components
    B=sc0.transform(sc.inverse_transform(g.means_)); C=np.corrcoef(np.vstack([g0.means_,B]))[:6,6:]; r,c=lsa(-C)
    rec("A2 sub-period",f"{y[0]}-{y[1]} ARI",round(ari(ref.loc[X.index],g.predict(Z)),3))
    rec("A2 sub-period",f"{y[0]}-{y[1]} matched correlations","; ".join(f"{names[i]} {C[i,j]:.2f}" for i,j in zip(r,c)))
p2=pop.sort_values(["panel_code","age","year"]).copy(); p2["population"]=(p2.population+p2.groupby(["panel_code","age"]).population.shift(1))/2
ma=pan.merge(p2.dropna(),on=["panel_code","year","age"]); Xa=feats(ma,years=(2009,2025)); Xb=feats(m,years=(2009,2025)); ga,Za=gmm(Xa.values); gb,Zb=gmm(Xb.values)
rec("A2 denominators","mid-year average vs year-end, 2009-2025, ARI",round(ari(gb.predict(Zb),ga.predict(Za)),3))
# --- A3
def icl(g,Z): P=g.predict_proba(Z); return g.bic(Z)-2*np.sum(P*np.log(np.clip(P,1e-300,1)))
bic=[];iclv=[];mins=[]
g7,_=gmm(X0.values,7); l7=g7.predict(Z0); esc=[k for k in range(6) if names[k]=="Escalator"][0]
rec("A3 diagnostics","K=7: reference escalator members falling in one component",f"{pd.Series(l7[(ref==esc).values]).value_counts().iloc[0]} of {(ref==esc).sum()}")
for K in range(3,13):
    g,_=gmm(X0.values,K); bic.append(g.bic(Z0)); iclv.append(icl(g,Z0)); mins.append(np.bincount(g.predict(Z0),minlength=K).min()); rec("A3 diagnostics",f"K={K} BIC / ICL / min size",f"{g.bic(Z0):.0f} / {icl(g,Z0):.0f} / {np.bincount(g.predict(Z0),minlength=K).min()}")
rng=np.random.default_rng(SEED); stab={}
for K in range(4,10):
    gK=GaussianMixture(K,covariance_type="diag",n_init=10,random_state=SEED).fit(Z0); base=gK.predict(Z0); a=[]
    for b in range(50):
        ix=rng.integers(0,len(Z0),len(Z0)); gb_=GaussianMixture(K,covariance_type="diag",n_init=3,random_state=int(rng.integers(1e9))).fit(Z0[ix]); a.append(ari(base,gb_.predict(Z0)))
    stab[K]=float(np.mean(a)); rec("A3 stability",f"K={K} mean ARI over 50 region-resampled refits",round(stab[K],3))
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams.update({"font.family":"DejaVu Sans","axes.unicode_minus":True})
fig,ax=plt.subplots(1,2,figsize=(13.5,5))
ks=list(range(3,13)); ax[0].plot(ks,bic,"-o",color="#1f4e79",lw=2,label="BIC"); ax[0].plot(ks,iclv,"--s",color="#e69f00",lw=2,label="ICL"); ax[0].legend()
for K,n in zip(ks,mins):
    if n<10: ax[0].annotate(f"smallest component: {n} region"+("s" if n>1 else ""),(K,bic[K-3]),xytext=(-70,45),textcoords="offset points",color="#d62728",fontsize=9,arrowprops=dict(arrowstyle="-",color="#d62728"))
ax[0].set_xlabel("K"); ax[0].set_ylabel("Information criterion"); ax[0].set_title("(a) BIC and ICL",fontsize=11)
ax[1].bar(list(stab),list(stab.values()),color=["#d62728" if K==6 else "#b8b8b8" for K in stab],width=.72); ax[1].set_xlabel("K"); ax[1].set_ylabel("Bootstrap stability (mean ARI)"); ax[1].set_title("(b) Bootstrap stability",fontsize=11)
for a_ in ax:
    for s in ("top","right"): a_.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig("FigA3.png",dpi=600)
# --- A4.2 connectivity partition
od=pd.read_parquet("od229_ext.parquet"); od=od[od.year.between(2008,2025)].groupby(["o","d"]).flow.sum().unstack(fill_value=0)
codes=sorted(set(od.index)|set(od.columns)); F=od.reindex(index=codes,columns=codes,fill_value=0).values.astype(float)
Pm=np.hstack([F/F.sum(1,keepdims=True),(F/F.sum(0,keepdims=True)).T])   # destination and origin composition profiles
U,S,_=np.linalg.svd(Pm-Pm.mean(0),full_matrices=False); E=U[:,:10]*S[:10]
kc=KMeans(6,n_init=20,random_state=SEED).fit(E); rec("A4.2 connectivity","composition profiles, spectral reduction (10 dims), k-means K=6: ARI vs modal roles",round(ari(ra.loc[codes],kc.labels_),3))
rec("A4.2 connectivity","same partition vs provinces",round(ari(pd.read_csv(REPO+"/data/role_assignment_229.csv").set_index("panel_code").sido.loc[codes],kc.labels_),3))
pd.DataFrame(out).to_csv("robustness_summary.csv",index=False)
