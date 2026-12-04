"""Figure 3: net exchange of the escalator and supplier-return roles with each partner role, by age band."""
import os, pathlib
REPO=os.environ.get("ESC_REPO", str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams.update({"font.family":"DejaVu Sans","axes.unicode_minus":True})
def lab(v):
    s=f"{v:+.1f}"
    return "0.0" if s in ("+0.0","-0.0") else s.replace("-","−")
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
z=np.load("flows_roles.npz"); N=z["N"]
R=["Escalator","Landing zone","High-turnover\nreception","Supplier–return","Gradual outflow","Low-mobility\nanchor"]; EN=["0–9","10s","20s","30s","40s","50s","60s","70+"]
cm=LinearSegmentedColormap.from_list("d",["#C2410C","#F1EFEA","#1D4ED8"])
fig,ax=plt.subplots(1,2,figsize=(11,4.6),constrained_layout=True)
for k,(r,t) in enumerate([(0,"(a) Escalator: net exchange with each partner role"),(3,"(b) Supplier–return: net exchange with each partner role")]):
    M=-N[:,r,:]/1e3; cols=[j for j in range(6) if j!=r]; M=M[:,cols].T
    v=np.abs(M).max(); im=ax[k].imshow(M,cmap=cm,norm=TwoSlopeNorm(0,-v,v),aspect="auto")
    ax[k].set_xticks(range(8),EN); ax[k].set_yticks(range(5),[R[j] for j in cols]); ax[k].set_xlabel("Age band"); ax[k].set_title(t,fontsize=10.5,loc="left")
    for i in range(5):
        for j in range(8): ax[k].text(j,i,lab(M[i,j]),ha="center",va="center",fontsize=8.5,color="white" if abs(M[i,j])>0.55*v else "#222")
    ax[k].set_xticks(np.arange(-.5,8),minor=True); ax[k].set_yticks(np.arange(-.5,5),minor=True); ax[k].grid(which="minor",color="white",lw=2); ax[k].tick_params(which="both",length=0)
    for s in ax[k].spines.values(): s.set_visible(False)
    cb=fig.colorbar(im,ax=ax[k],shrink=.85,pad=.02); cb.set_label("Net flow (thousand persons per year)",fontsize=8.5); cb.outline.set_visible(False)
fig.savefig("Fig3_interrole_net_flows.png",dpi=600)
