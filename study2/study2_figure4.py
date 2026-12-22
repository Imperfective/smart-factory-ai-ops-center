"""Study 2, Figure 4: plan completion, factory energy per shift and operating loss per mode.

Points are means over the 420 confirmatory shifts of a mode; bars are 95% intervals from 10,000 bootstrap resamples of the
210 scenarios (both loads of a scenario stay together). Reads results/runs_rules.jsonl and results/runs_model.jsonl,
writes results/figure4_values.csv and results/Figure4_study2.png.

    python study2/study2_figure4.py
"""
import os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
sys.path.insert(0, HERE)
import study2_analyze as S

MODES = ["R0", "R1", "R1s", "R2", "R3r", "R3", "R4r", "R4", "R5"]
MAKER = dict(R0="rules", R1="rules", R1s="rules", R3r="rules", R4r="rules", R2="model", R3="model", R4="model", R5="planner")
COL = dict(rules="#4D4D4D", model="#1F6FB2", planner="#C8641B"); MK = dict(rules="o", model="s", planner="^")
YPOS = dict(zip(MODES, [0, 1, 2, 3, 4.6, 5.6, 7.2, 8.2, 9.2]))

d = S.load([os.path.join(RES, "runs_rules.jsonl"), os.path.join(RES, "runs_model.jsonl")]); d = d[d.overrides == "{}"]
rng = np.random.default_rng(7); rows = []
for m in MODES:
    g = d[d.arm == m]
    for metric in ("target_met", "factory_kwh_total", "cost_balanced"):
        s = g.groupby("seed")[metric].agg(["sum", "count"]); a, c = s["sum"].to_numpy(float), s["count"].to_numpy(float)
        idx = rng.integers(0, len(a), size=(10000, len(a))); b = a[idx].sum(1) / c[idx].sum(1)
        rows.append(dict(mode=m, metric=metric, mean=g[metric].mean(), lo=np.quantile(b, 0.025), hi=np.quantile(b, 0.975), shifts=len(g), scenarios=len(a)))
F = pd.DataFrame(rows); F.to_csv(os.path.join(RES, "figure4_values.csv"), index=False)

plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlelocation": "left", "legend.frameon": False, "xtick.direction": "out", "ytick.direction": "out", "savefig.dpi": 400, "savefig.bbox": "tight"})
fig, axs = plt.subplots(1, 3, figsize=(7.2, 3.4), sharey=True, gridspec_kw=dict(wspace=0.16, left=0.2, right=0.985, top=0.86, bottom=0.22))
spec = [("target_met", "Shifts that met the plan\n(share)", "Completion rises"), ("factory_kwh_total", "Energy per shift (kWh)\nlower is better", "Energy use falls"), ("cost_balanced", "Operating loss\nlower is better", "Rules cost least")]
for ax, (metric, xl, title), letter in zip(axs, spec, "abc"):
    for m in MODES:
        r = F[(F["mode"] == m) & (F.metric == metric)].iloc[0]; k = MAKER[m]
        ax.errorbar(r["mean"], YPOS[m], xerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], fmt=MK[k], color=COL[k], ms=5, lw=1.2, capsize=2, mfc=COL[k], mec=COL[k])
    for yb in (3.8, 6.4):
        ax.axhline(yb, color="#CFCFCF", lw=0.6)
    ax.set_xlabel(xl); ax.set_title(title); ax.margins(x=0.06); ax.set_ylim(9.9, -0.7)
    ax.text(-0.1 if letter != "a" else -0.42, 1.02, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom", ha="left")
axs[0].set_yticks([YPOS[m] for m in MODES]); axs[0].set_yticklabels(MODES)
for txt, y in (("basic\ngate", 1.5), ("validation\n+ full gate", 5.1), ("+ live power\nand network", 8.2)):
    axs[0].text(-0.2, y, txt, transform=axs[0].get_yaxis_transform(), ha="right", va="center", fontsize=8, color="#4D4D4D")
h = [plt.Line2D([], [], marker=MK[k], color=COL[k], ls="", ms=5, label=lab) for k, lab in (("rules", "fixed rules"), ("model", "decision model"), ("planner", "planner"))]
axs[2].legend(handles=h, loc="lower right", handletextpad=0.3, borderaxespad=0.2)
fig.savefig(os.path.join(RES, "Figure4_study2.png")); plt.close(fig)
print(F.pivot(index="mode", columns="metric", values="mean").loc[MODES].round(4))
