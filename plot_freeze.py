"""Build comparison table and graphs from frozen experiment outputs."""
from pathlib import Path
import csv
import sys

root=Path(__file__).resolve().parent
deps=root/".solver-deps"
if deps.is_dir(): sys.path.insert(0,str(deps))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

out=root/"docs" / "evidence"
def read(name):
    with (out/f"{name}.csv").open(encoding="utf-8-sig",newline="") as f:
        return {r["case"]:r for r in csv.DictReader(f)}

def plot(fig,name):
    fig.tight_layout()
    fig.savefig(out/f"{name}.png",dpi=180)
    plt.close(fig)

sensitivity=read("freeze_sensitivity")
budgets=read("freeze_budgets")
rows=[]
for scope in ("four","five"):
    for method,r in [("flexible greedy",sensitivity[f"freeze_{scope}_greedy"]),
                     ("MILP with 30-second preference budget",budgets[f"freeze_{scope}_30s"])]:
        keys=("demand","served","unserved","hard_conflicts","eligible_sections","cch",
              "home_matches","lecture_room_pairs","seat_utilization","unused_seats","seconds")
        rows.append(dict(scope=scope,method=method)|{k:r[k] for k in keys})
with (out/"freeze_fair_comparison.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)

demands=(60,120,180,240,400,500,1000)
fig,ax=plt.subplots(figsize=(7.5,4))
ax.plot(demands,demands,linestyle=":",color="#777777",label="All demand served")
for scope,color in (("four","#147875"),("five","#955a26")):
    values=[int(sensitivity[f"freeze_{scope}_demand_{n}"]["served"]) for n in demands]
    greedy=[int(sensitivity[f"freeze_{scope}_greedy_demand_{n}"]["served"]) for n in demands]
    ax.plot(demands,values,marker="o",color=color,label=f"{scope.title()} courses, MILP")
    ax.scatter(demands,greedy,facecolors="none",edgecolors=color,s=80,
               label=f"{scope.title()} courses, greedy")
ax.set(xlabel="Simulated student demand",ylabel="Students placed",title="Greedy and MILP reach the same seat count")
ax.legend(frameon=False,ncol=2,fontsize=8)
plot(fig,"freeze_demand")

fig,axes=plt.subplots(1,2,figsize=(8.8,3.7),sharey=True)
for ax,scope in zip(axes,("four","five")):
    values=[budgets[f"freeze_{scope}_{b}s"] for b in (5,30,60)]
    ax.plot((5,30,60),[float(r["preference_objective"]) for r in values],marker="o",color="#147875",label="Incumbent")
    ax.plot((5,30,60),[float(r["preference_bound"]) for r in values],marker="x",ls="--",color="#955a26",label="Lower bound")
    ax.set(title=f"{scope.title()} courses",xlabel="Time limit (s)",xticks=[5,30,60])
axes[0].set_ylabel("Weighted cost (lower is better)")
axes[0].legend(frameon=False)
plot(fig,"freeze_preference_budgets")
