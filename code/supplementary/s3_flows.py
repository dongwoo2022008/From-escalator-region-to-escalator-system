"""Age-specific flows between functional roles (fixed modal roles, 229 regions, 2008-2025)."""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import pandas as pd, numpy as np
SEED=20260716
AGES=["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]; EN=["0-9","10s","20s","30s","40s","50s","60s","70+"]
R=["Escalator","Landing zone","High-turnover reception","Supplier-return","Gradual outflow","Low-mobility anchor"]
SH=["ESC","LAND","RECEP","SUPP","GRAD","ANCH"]
ra=pd.read_csv(REPO+"/data/role_assignment_229.csv"); codes=np.array(sorted(ra.panel_code)); ix={c:i for i,c in enumerate(codes)}
role=ra.set_index("panel_code").loc[codes,"role"].map({r:i for i,r in enumerate(R)}).values
sido=codes//1000
od=pd.read_parquet("od229_ext.parquet"); od=od[(od.year>=2008)]
def cube(d):  # age x 229 x 229 annual-average flows
    A=np.zeros((8,229,229)); ny=d.year.nunique()
    a=d.ageGroup.map({x:i for i,x in enumerate(AGES)}).values; o=d.o.map(ix).values; dd=d.d.map(ix).values
    np.add.at(A,(a,o,dd),d.flow.values); return A/ny
A=cube(od)
def agg(A,lab):
    H=np.eye(6)[lab]  # 229x6
    return np.einsum("aij,ir,js->ars",A,H,H)
F=agg(A,role)
def eff(F): 
    N=F-F.transpose(0,2,1); G=F+F.transpose(0,2,1); return N,np.divide(N,G,out=np.zeros_like(N),where=G>0)
N,E=eff(F)
# permutation nulls: (a) unrestricted relabelling, (b) within-province relabelling
rng=np.random.default_rng(SEED); B=2000
def perm_within(lab):
    out=lab.copy()
    for s in np.unique(sido):
        m=np.where(sido==s)[0]; out[m]=rng.permutation(lab[m])
    return out
En=np.zeros((2,B,8,6,6))
for b in range(B):
    En[0,b]=eff(agg(A,rng.permutation(role)))[1]; En[1,b]=eff(agg(A,perm_within(role)))[1]
def p2(obs,null): return (1+np.sum(np.abs(null-null.mean(0))>=np.abs(obs-null.mean(0)),axis=0))/(B+1)
P0=p2(E,En[0]); P1=p2(E,En[1])
np.savez("flows_roles.npz",F=F,N=N,E=E,P0=P0,P1=P1,null_mean0=En[0].mean(0),null_mean1=En[1].mean(0))
pd.set_option("display.width",250)
print("Annual-average gross flows between roles, all ages (thousand persons); rows=origin, cols=destination")
print(pd.DataFrame(F.sum(0)/1e3,index=SH,columns=SH).round(1))
print("share of inter-municipal moves crossing role boundary: %.3f"%(1-np.trace(F.sum(0))/F.sum()))
for a in [0,1,2,3,4,5,6,7]:
    print(f"\n== age {EN[a]}: net flow row->col (persons/yr) | efficiency | p(unrestricted) | p(within-province)")
    print(pd.DataFrame(N[a],index=SH,columns=SH).round(0).astype(int))
    print(pd.DataFrame(E[a],index=SH,columns=SH).round(3))
# prespecified linkages
tests=[("Boarding: SUPP->ESC, 20s",2,3,0),("Boarding: ANCH->ESC, 20s",2,5,0),("Boarding: GRAD->ESC, 20s",2,4,0),
       ("Boarding: SUPP->ESC, 10s",1,3,0),
       ("Alighting: ESC->LAND, 30s",3,0,1),("Alighting: ESC->GRAD, 30s",3,0,4),("Alighting: ESC->RECEP, 30s",3,0,2),("Alighting: ESC->LAND, 0-9",0,0,1),("Alighting: ESC->LAND, 40s",4,0,1),
       ("Return: ESC->SUPP, 50s",5,0,3),("Return: GRAD->SUPP, 50s",5,4,3),("Return: ANCH->SUPP, 50s",5,5,3),("Return: ESC->SUPP, 60s",6,0,3),("Return: GRAD->SUPP, 60s",6,4,3),
       ("Contrast: SUPP->ESC, 30s",3,3,0),("Contrast: SUPP->ESC, 40s",4,3,0),("Contrast: ESC->LAND, 20s",2,0,1)]
rows=[]
for nm,a,r,s in tests:
    rows.append((nm,int(round(N[a,r,s])),int(round(F[a,r,s])),int(round(F[a,s,r])),round(E[a,r,s],3),round(En[0,:,a,r,s].mean(),3),round(P0[a,r,s],4),round(En[1,:,a,r,s].mean(),3),round(P1[a,r,s],4)))
T=pd.DataFrame(rows,columns=["linkage","net/yr","gross r->s","gross s->r","eff","null(unres)","p","null(within-prov)","p_wp"]); print("\n",T.to_string(index=False)); T.to_csv("tableX_linkages.csv",index=False)
# composition of escalator boarding and alighting
print("\nEscalator 20s inflow by origin role (%):",dict(zip(SH,(100*F[2,:,0]/F[2,:,0].sum()).round(1))))
print("All 20s out-moves by origin role (%):   ",dict(zip(SH,(100*F[2].sum(1)/F[2].sum()).round(1))))
print("Escalator 30s outflow by dest role (%): ",dict(zip(SH,(100*F[3,0,:]/F[3,0,:].sum()).round(1))))
print("All 30s in-moves by dest role (%):      ",dict(zip(SH,(100*F[3].sum(0)/F[3].sum()).round(1))))
print("Escalator net by age & partner (persons/yr; + = escalator gains):")
print(pd.DataFrame(-N[:,0,:],index=EN,columns=SH).round(0).astype(int))
print("Supplier net by age & partner (+ = supplier gains):")
print(pd.DataFrame(-N[:,3,:],index=EN,columns=SH).round(0).astype(int))
# early vs late
for nm,(y0,y1) in {"early 2008-11":(2008,2011),"late 2022-25":(2022,2025)}.items():
    Fp=agg(cube(od[(od.year>=y0)&(od.year<=y1)]),role); Np,Ep=eff(Fp)
    print(nm,"| SUPP->ESC 20s net %d eff %.3f | ESC->LAND 30s net %d eff %.3f | ESC->GRAD 30s net %d eff %.3f | ESC->SUPP 50s net %d eff %.3f | GRAD->SUPP 50s net %d eff %.3f"%(Np[2,3,0],Ep[2,3,0],Np[3,0,1],Ep[3,0,1],Np[3,0,4],Ep[3,0,4],Np[5,0,3],Ep[5,0,3],Np[5,4,3],Ep[5,4,3]))
