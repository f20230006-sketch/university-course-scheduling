"""Generate the demand and room-fit review plots from the measured CSVs."""
from pathlib import Path
import csv
import sys

local_deps = Path(__file__).resolve().parent / '.solver-deps'
if local_deps.is_dir():
    sys.path.insert(0, str(local_deps))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent / "docs" / "evidence"
def rows(name):
    with (root / f"{name}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))

def save(fig, name):
    fig.tight_layout()
    fig.savefig(root / f"{name}.png", dpi=180)
    plt.close(fig)

fig, ax = plt.subplots(figsize=(7.3, 4))
demand = [r for r in rows("timetable_experiments") if r["case"].startswith("demand_")]
x = [r["demand"] for r in demand]
served = [int(r["served"]) for r in demand]
unserved = [int(r["unserved"]) for r in demand]
ax.bar(x, served, label="Placed", color="#147875")
ax.bar(x, unserved, bottom=served, label="Unallocated", color="#debc7a")
ax.set(xlabel="Simulated demand", ylabel="Students", title="Four-course case under reviewed constraints")
ax.legend(frameon=False)
save(fig, "demand")

fig, ax = plt.subplots(figsize=(7.3, 4))
results = rows("room_comparison")
for offset, field, name, color in [(-.24,"original","Original","#788b99"),(0,"greedy","Greedy","#debc7a"),(.24,"exact","Integer model","#147875")]:
    bars = ax.bar([i+offset for i in range(len(results))], [int(r[field]) for r in results], width=.22, label=name, color=color)
    ax.bar_label(bars, padding=2)
ax.set_xticks(range(len(results)), ["Simulated registration","Higher enrolment"])
ax.set(ylabel="Unused seats", title="Room reassignment on identical HSS lecture inputs", ylim=(0,550))
ax.legend(frameon=False)
save(fig, "room_fit")
