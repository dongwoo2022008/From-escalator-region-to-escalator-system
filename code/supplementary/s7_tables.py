"""Dump every number cited in the revised manuscript/appendix for the inter-role flow analysis into CSVs (source of record)."""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np, pandas as pd
z=np.load("flows_roles.npz"); F,N,E,P0,P1=z["F"],z["N"],z["E"],z["P0"],z["P1"]
R=["Escalator","Landing zone","High-turnover reception","Supplier-return","Gradual outflow","Low-mobility anchor"]; EN=["0-9","10s","20s","30s","40s","50s","60s","70+"]
rows=[]
for a in range(8):
    for r in range(6):
        for s in range(6):
            if r!=s: rows.append(dict(age=EN[a],origin=R[r],dest=R[s],gross=round(F[a,r,s],1),net_r_to_s=round(N[a,r,s],1),efficiency=round(E[a,r,s],4),p_unrestricted=round(P0[a,r,s],4),p_within_province=round(P1[a,r,s],4)))
pd.DataFrame(rows).to_csv("tableA_interrole_flows_full.csv",index=False)
esc=pd.DataFrame(-N[:,0,:].T,index=R,columns=EN).drop(index="Escalator"); sup=pd.DataFrame(-N[:,3,:].T,index=R,columns=EN).drop(index="Supplier-return")
for d_,f_ in ((esc,"tableA_escalator_net_by_partner.csv"),(sup,"tableA_supplier_net_by_partner.csv")):
    r_=d_.round(0).astype(int); r_.loc["All partners"]=d_.sum(0).round(0).astype(int); r_.to_csv(f_)   # totals are rounded from the unrounded sums
facts={}
facts["share_cross_role_all_ages"]=1-np.trace(F.sum(0))/F.sum()
facts["total_intermunicipal_avg_per_year"]=F.sum()
g20=esc["20s"]; facts["esc_20s_net_gain_total"]=g20.sum()
for k,v in g20.items(): facts[f"esc_20s_gain_share_{k}"]=v/g20.sum()
l30=-esc["30s"]; facts["esc_30s_net_loss_total"]=l30.sum()
for k,v in l30.items(): facts[f"esc_30s_loss_share_{k}"]=v/l30.sum()
facts["esc_signs_10s_20s_all_positive"]=bool((esc[["10s","20s"]]>0).all().all()); facts["esc_signs_other_ages_all_negative"]=bool((esc.drop(columns=["10s","20s"])<0).all().all())
facts["esc_10s_min_partner_net"]=esc["10s"].min()
facts["supp_20s_all_negative"]=bool((sup["20s"]<0).all()); 
for a in ["40s","50s","60s"]:
    for k,v in sup[a].items(): facts[f"supp_{a}_net_from_{k}"]=v
for k,v in sup["20s"].items(): facts[f"supp_20s_net_from_{k}"]=v
facts["supp_share_of_esc_20s_gross_inflow"]=F[2,3,0]/F[2,:,0].sum(); facts["supp_share_of_all_20s_outmoves"]=F[2,3,:].sum()/F[2].sum()
facts["anch_share_of_esc_20s_gross_inflow"]=F[2,5,0]/F[2,:,0].sum(); facts["anch_share_of_all_20s_outmoves"]=F[2,5,:].sum()/F[2].sum()
facts["grad_to_land_30s_net"]=N[3,4,1]; facts["grad_to_land_30s_eff"]=E[3,4,1]; facts["grad_to_land_30s_p_wp"]=P1[3,4,1]
def indep(M): return np.outer(M.sum(1),M.sum(0))/M.sum()
D=pd.read_csv("tableX_net_vs_marginal.csv"); facts["corr_net_obs_vs_marginal"]=np.corrcoef(D.net_obs,D.net_marg)[0,1]; facts["share_absnet_not_marginal"]=D.excess.abs().sum()/D.net_obs.abs().sum()
oe=[]
for a in range(8):
    X=F[a]/indep(F[a])
    for r in range(6):
        for s in range(6): oe.append(dict(age=EN[a],origin=R[r],dest=R[s],obs_over_exp=round(X[r,s],3)))
pd.DataFrame(oe).to_csv("tableA_obs_over_expected.csv",index=False)
pd.Series(facts).to_csv("facts_flows.csv",header=["value"])
pd.set_option("display.width",250); pd.set_option("display.max_rows",200)
print(pd.Series(facts).round(4).to_string()); print(esc.round(0).astype(int)); print(sup.round(0).astype(int)); print(pd.read_csv("tableX_linkages.csv").to_string())
o=pd.DataFrame(oe); print(o[o.age=="30s"].pivot(index="origin",columns="dest",values="obs_over_exp").loc[R,R].round(2)); print(o[o.age=="20s"].pivot(index="origin",columns="dest",values="obs_over_exp").loc[R,R].round(2))
