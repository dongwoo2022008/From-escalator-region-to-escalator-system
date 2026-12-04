"""Rebuild the harmonized origin-destination flows (229 municipalities), the marginal panel and the annual schedules;
compare with data/TableA1_annual_totals.csv and data/schedules_229_periodmean_en.csv.
Outputs: od229_ext.parquet, panel_229_flows.csv, sched_annual.pkl"""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import pandas as pd, numpy as np, csv, sys
RAW=os.environ.get("ESC_RAW_JSON","od_json")   # folder of origin-destination edge lists: flow-all__sgg__<year>__<age>__ALL.json
AGES=["10세이하","10대","20대","30대","40대","50대","60대","70대이상"]
import json
parts=[]
for yr in range(2006,2026):
    for a in AGES:
        d=pd.DataFrame(json.load(open(os.path.join(RAW,f"flow-all__sgg__{yr}__{a}__ALL.json"),encoding="utf-8"))["data"])
        d["year"]=yr; d["ageGroup"]=a; parts.append(d[["year","ageGroup","ori","des","flow"]])
df=pd.concat(parts,ignore_index=True); print("rows",len(df))
M={}
for r in csv.DictReader(open(REPO+"/data/sgg_harmonize_map.csv",encoding="utf-8-sig")):
    if r["panel_code"]: M[int(r["raw_code"])]=int(r["panel_code"])
roles=pd.read_csv(REPO+"/data/role_assignment_229.csv"); ROSTER=set(roles.panel_code)
assert len(ROSTER)==229
df=df[(df.ori!=44730)&(df.des!=44730)].copy()
df["o"]=df.ori.map(lambda x:M.get(x,x)); df["d"]=df.des.map(lambda x:M.get(x,x))
un=(set(df.o)|set(df.d))-ROSTER; assert not un, un
od=df.groupby(["year","ageGroup","o","d"],as_index=False).flow.sum()
ext=od[od.o!=od.d]
# verify Table A1
tA=pd.read_csv(REPO+"/data/TableA1_annual_totals.csv")
tot=ext.groupby("year").flow.sum(); selfm=od[od.o==od.d].groupby("year").flow.sum()
chk=tA.assign(mine=tA.Year.map(tot),selfmine=tA.Year.map(selfm))
chk["d1"]=chk.mine-chk["Inter-municipal movers"]; chk["d2"]=chk.selfmine-chk["Within-municipality moves"]
print(chk[["Year","Inter-municipal movers","mine","d1","d2"]].to_string())
ext.to_parquet("od229_ext.parquet")
# marginal panel
inn=ext.groupby(["d","year","ageGroup"]).flow.sum().rename("in_ext"); out=ext.groupby(["o","year","ageGroup"]).flow.sum().rename("out_ext")
inn.index.names=out.index.names=["panel_code","year","age"]
sf=od[od.o==od.d].rename(columns={"o":"panel_code","ageGroup":"age"}).set_index(["panel_code","year","age"]).flow.rename("self_flow")
pan=pd.concat([inn,out,sf],axis=1).fillna(0).astype(int).reset_index()
# population denominators (KOSIS DT_1B04006, eight age bands on the 229 geography)
pop=pd.read_csv(REPO+"/data/pop_229.csv",encoding="utf-8-sig")
assert pop.panel_code.nunique()==229 and set(pop.panel_code)==ROSTER
print("pop region-years:",pop.groupby("year").panel_code.nunique().to_dict())
m=pan.merge(pop,on=["panel_code","year","age"],how="inner")
m=m[m.population>0]
m["net"]=(m.in_ext-m.out_ext)/m.population; m["to"]=(m.in_ext+m.out_ext)/m.population
W=m.pivot_table(index=["panel_code","year"],columns="age",values=["net","to"])
W=W.dropna(); W=W[[("net",a) for a in AGES]+[("to",a) for a in AGES]]
print("region-year schedules:",len(W),"(paper: 4,118)")
W.to_pickle("sched_annual.pkl"); pan.sort_values(["panel_code","year","age"]).to_csv("panel_229_flows.csv",index=False,encoding="utf-8-sig")
# compare period means with published table
pub=pd.read_csv(REPO+"/data/schedules_229_periodmean_en.csv").set_index("panel_code").sort_index()
mine=W.groupby("panel_code").mean().sort_index(); mine.columns=pub.columns
d=(mine-pub).abs()
print("period-mean schedule vs published: max abs diff",d.values.max(),"| median",np.median(d.values),"| corr",np.corrcoef(mine.values.ravel(),pub.values.ravel())[0,1])
print(d.max().round(5).to_dict())
print("worst regions:",d.max(axis=1).sort_values(ascending=False).head(8).round(4).to_dict())
