"""Appendix figure: Seoul mean escalator membership, absolute vs relative criteria."""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams.update({"font.family":"DejaVu Sans","axes.unicode_minus":True})
d=pd.read_csv("tableY_seoul_series.csv").pivot(index="year",columns="variant",values="seoul_escalator")
S=[("base","Absolute (fixed role space)","#257de0","-"),("demean","Year-demeaned schedules","#f47230","--"),("deflate","Deflated by national turnover","#00b894","-.")]
fig,ax=plt.subplots(figsize=(7.2,4.2),constrained_layout=True)
for k,l,c,ls in S:
    ax.plot(d.index,d[k],color=c,lw=2,ls=ls,marker="o",ms=4,label=l)
ax.axvspan(2007.6,2011.4,color="#000",alpha=.05,lw=0); ax.axvspan(2021.6,2025.4,color="#000",alpha=.05,lw=0)
ax.set_ylim(0,0.8); ax.set_xlim(2007.5,2025.5); ax.set_xticks(range(2008,2026,2)); ax.set_ylabel("Mean escalator membership, 25 Seoul districts"); ax.set_xlabel("Year")
ax.grid(axis="y",color="#ddd",lw=.6); ax.set_axisbelow(True)
for s in ["top","right"]: ax.spines[s].set_visible(False)
ax.legend(frameon=False,loc="lower left",fontsize=9)
fig.savefig("FigA7_seoul_abs_vs_relative.png",dpi=600)
print(d.round(2).T)
