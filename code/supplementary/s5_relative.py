"""Does the reconfiguration survive removal of the national mobility decline?
Variants: base | (i) additive year-demeaning of all 16 dims | (ii) multiplicative deflation by national age-specific turnover | (iii) turnover dims only.
Outputs: tableY_relative.csv, tableY_transitions_<v>.csv, tableY_membership_means.csv, tableY_fdr_cells.csv, tableY_seoul_series.csv, tableY_turnover_index.csv"""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import pandas as pd, numpy as np
SEED=20260716; B=1000
g=np.load("gmm.npz",allow_pickle=True); names=list(g["names"]); mu,cov,wt,sm,ss=g["means"],g["covs"],g["weights"],g["sm"],g["ss"]
S=pd.read_pickle("sched_annual.pkl"); codes=S.index.get_level_values(0).values; years=S.index.get_level_values(1).values
pan=pd.read_csv("panel_229_flows.csv"); pop=pd.read_csv(REPO+"/data/pop_229.csv",encoding="utf-8-sig")
AGES=["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]; EN=["0-9","10s","20s","30s","40s","50s","60s","70+"]
LOW=["Supplier-return","Gradual outflow","Low-mobility anchor"]; lowi=[names.index(x) for x in LOW]; hii=[i for i in range(6) if i not in lowi]
def score(X):
    Z=(X-sm)/ss
    W=np.mean([Z[codes==c].var(axis=0) for c in np.unique(codes)],axis=0)
    ll=np.stack([-0.5*((Z-mu[k])**2/(cov[k]+W)).sum(1)-0.5*np.log(2*np.pi*(cov[k]+W)).sum()+np.log(wt[k]) for k in range(6)],1)
    ll-=ll.max(1,keepdims=True); e=np.exp(ll); return e/e.sum(1,keepdims=True)
summ=[];memrows=[];cellrows=[];seoulrows=[]
def analyse(X,key,label):
    P=score(X); uc=np.unique(codes)
    cube=np.full((len(uc),18,6),np.nan); ci={c:i for i,c in enumerate(uc)}
    for c,y,p in zip(codes,years,P): cube[ci[c],y-2008]=p
    full=~np.isnan(cube[:,:4,0]).any(1); C=cube[full]
    def stats(C):
        e=np.nanmean(C[:,0:4],1).argmax(1); l=np.nanmean(C[:,14:18],1).argmax(1)
        T=np.zeros((6,6),int); np.add.at(T,(e,l),1)
        return T,(e!=l).sum(),T[np.ix_(hii,lowi)].sum()-T[np.ix_(lowi,hii)].sum()
    T,n,d=stats(C); rng=np.random.default_rng(SEED); nn=np.zeros(B,int); dn=np.zeros(B,int); Tn=np.zeros((B,6,6),int)
    for b in range(B):
        Cp=np.stack([row[rng.permutation(18)] for row in C]); Tn[b],nn[b],dn[b]=stats(Cp)
    cells=[(i,j) for i in range(6) for j in range(6) if i!=j and T[i,j]>0]
    ps=sorted([((1+np.sum(Tn[:,i,j]>=T[i,j]))/(B+1),i,j) for i,j in cells]); m=len(ps); thr=0
    for r,(p,i,j) in enumerate(ps,1):
        if p<=0.05*r/m: thr=r
    for r,(p,i,j) in enumerate(ps,1):
        cellrows.append(dict(variant=key,frm=names[i],to=names[j],count=int(T[i,j]),null_mean=round(Tn[:,i,j].mean(),2),p=round(p,4),fdr_sig=int(r<=thr),
                             direction=("down" if (i in hii and j in lowi) else "up" if (i in lowi and j in hii) else "within")))
    em=np.nanmean(cube[:,0:4],(0,1)); lm=np.nanmean(cube[:,14:18],(0,1))
    for k in range(6): memrows.append(dict(variant=key,role=names[k],early=round(em[k],3),late=round(lm[k],3)))
    seoul=np.array([11000<c<12000 for c in uc]); ei=names.index("Escalator"); se=np.nanmean(cube[seoul][:,:,ei],0)
    for y,v in zip(range(2008,2026),se): seoulrows.append(dict(variant=key,year=y,seoul_escalator=round(v,4)))
    pd.DataFrame(T,index=names,columns=names).to_csv(f"tableY_transitions_{key}.csv")
    p_n=(1+np.sum(nn>=n))/(B+1); p_d=(1+np.sum(np.abs(dn-dn.mean())>=abs(d-dn.mean())))/(B+1)
    summ.append(dict(variant=key,label=label,changed=int(n),N=len(C),null_changed=round(nn.mean(),1),p_changed=round(p_n,4),net_low=int(d),null_net_low=round(dn.mean(),1),p_net_low=round(p_d,4),
                     fdr_sig=thr,cells=m,fdr_down=sum(1 for r in cellrows if r["variant"]==key and r["fdr_sig"] and r["direction"]=="down"),
                     fdr_up=sum(1 for r in cellrows if r["variant"]==key and r["fdr_sig"] and r["direction"]=="up"),
                     fdr_within=sum(1 for r in cellrows if r["variant"]==key and r["fdr_sig"] and r["direction"]=="within"),
                     seoul_early=round(se[:4].mean(),3),seoul_late=round(se[14:].mean(),3),seoul_early_min=round(se[:4].min(),2),seoul_early_max=round(se[:4].max(),2),seoul_late_min=round(se[14:].min(),2),seoul_late_max=round(se[14:].max(),2)))
X=S.values.copy(); analyse(X,"base","Absolute (as published)")
Xa=X.copy(); gm=X.mean(0)
for y in np.unique(years): Xa[years==y]+= gm-X[years==y].mean(0)
analyse(Xa,"demean","Year-demeaned schedules (all 16 dimensions)")
m=pan.merge(pop,on=["panel_code","year","age"]); nat=m.groupby(["year","age"]).apply(lambda d:(d.in_ext+d.out_ext).sum()/d.population.sum(),include_groups=False).unstack()[AGES]
idx=nat/nat.mean(0); t=idx.copy(); t.columns=EN; t.round(3).to_csv("tableY_turnover_index.csv")
natr=nat.copy(); natr.columns=EN; (100*natr).round(2).to_csv("tableY_national_turnover_rate.csv")
Xm=X.copy()
for y in np.unique(years):
    f=idx.loc[y].values; Xm[years==y,:8]/=f; Xm[years==y,8:]/=f
analyse(Xm,"deflate","Deflated by national age-specific turnover index")
Xt=X.copy()
for y in np.unique(years): Xt[years==y,8:]/=idx.loc[y].values
analyse(Xt,"deflate_to","Turnover dimensions deflated only")
pd.DataFrame(summ).to_csv("tableY_relative.csv",index=False); pd.DataFrame(memrows).to_csv("tableY_membership_means.csv",index=False)
pd.DataFrame(cellrows).to_csv("tableY_fdr_cells.csv",index=False); pd.DataFrame(seoulrows).to_csv("tableY_seoul_series.csv",index=False)
pd.set_option("display.width",250); print(pd.DataFrame(summ).drop(columns="label").T)
print(pd.DataFrame(memrows).pivot(index="role",columns="variant",values=["early","late"]))
c=pd.DataFrame(cellrows); print(c[c.fdr_sig==1].sort_values(["variant","count"],ascending=[True,False]).to_string(index=False))
print(t.round(2).loc[[2008,2011,2015,2020,2022,2025]])
