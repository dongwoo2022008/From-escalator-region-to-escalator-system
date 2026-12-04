"""Appendix Figure A8.1: annual corrected membership trajectories of four marker municipalities."""
import pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
matplotlib.rcParams.update({"font.family":"DejaVu Sans","axes.unicode_minus":True})
m=pd.read_pickle("mem_corrected.pkl")
ROLES=[("Escalator","#e6194b",2.4),("Landing zone","#3cb44b",1.6),("High-turnover reception","#911eb4",1.6),
       ("Supplier-return","#c9a35a",1.6),("Gradual outflow","#42a7c6",1.6),("Low-mobility anchor","#9fb6cf",1.6)]
PANELS=[(36110,"(a) Sejong"),(41590,"(b) Hwaseong"),(11680,"(c) Gangnam"),(11620,"(d) Gwanak")]
fig,axs=plt.subplots(2,2,figsize=(10,6.6),sharex=True,sharey=True)
for ax,(code,title) in zip(axs.ravel(),PANELS):
    d=m.loc[code]
    for r,c,lw in ROLES: ax.plot(d.index,d[r],color=c,lw=lw,label=r.replace("-","–") if r=="Supplier-return" else r)
    if code==36110: ax.axvline(2012,color="#777",ls="--",lw=1)
    ax.set_title(title,fontsize=11,fontweight="bold"); ax.set_xlim(2007.5,2025.5); ax.set_xticks(range(2008,2026,4)); ax.set_ylim(-0.04,1.04)
    ax.grid(color="#ddd",ls=":",lw=.8)
for ax in axs[:,0]: ax.set_ylabel("Membership")
for ax in axs[1]: ax.set_xlabel("Year")
h,l=axs[0,0].get_legend_handles_labels(); fig.legend(h,l,loc="lower center",ncol=6,frameon=False,fontsize=8.5)
fig.tight_layout(rect=(0,0.05,1,1)); fig.savefig("FigA8_1_trajectories.png",dpi=600)
