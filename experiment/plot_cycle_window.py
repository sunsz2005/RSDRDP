"""Draw the local sums for the two periodic cycle labellings."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch

fig, ax = plt.subplots(figsize=(7, 2.85))
ax.set(aspect="equal", xlim=(-2.9, 5.4), ylim=(-1.5, 1.65))
ax.axis("off")

def vertex(x, y, label):
    ax.add_patch(Circle((x, y), .19, facecolor="white", edgecolor="black", zorder=3))
    ax.text(x, y, str(label).replace("-", "−"), ha="center", va="center", fontsize=11, zorder=4)

for y, name, centre, total in [(1.15, "Nominal", -1, 1), (-.18, "Budget two", 1, 3)]:
    ax.text(-1.32, y, name, ha="right", va="center", fontsize=11)
    ax.plot([-.86, 2.86], [y, y], color="black", linewidth=1.2)
    for x in (-1.03, 3.03):
        ax.text(x, y, "⋯", va="center", ha="center", fontsize=13)
    ax.add_patch(FancyBboxPatch((-.35,y-.32),2.70,.64,
                 boxstyle="round,pad=0.025", facecolor="#e8eef1", edgecolor="#60717b", zorder=0))
    for x, label in enumerate([3,centre,-1]):
        vertex(x,y,label)
    ax.text(3.35, y, f"Initial sum = {total}", va="center",fontsize=11)
for x in (.38,1.62):
    ax.plot([1,x],[-.18,-1.15], "--", color="#435b68",linewidth=1.4)
    vertex(x,-1.15,-1)
ax.text(3.35,-1.15,"Final sum = 1",va="center",fontsize=11)
fig.savefig(Path(__file__).resolve().parents[1]/"RSDRDP_IJCSE/cycle_window.pdf",
            bbox_inches="tight",pad_inches=.05,metadata={"CreationDate":None})
