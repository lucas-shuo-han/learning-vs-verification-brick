"""python figs.py main_final.jsonl  -> fig_cost_quality.png, fig_failure_types.png (static figures for the report)."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

R = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
n = len(R)
GROUP = {"N": ("no correction", "#666666"), "R": ("no correction", "#666666"), "H": ("official sampler", "#257de0"),
         "S": ("local support rule", "#00b894"), "G6": ("global rollback", "#f47230"), "G0": ("global rollback", "#f47230"),
         "C": ("global rollback", "#f47230"), "X": ("global rollback", "#f47230"), "SG": ("support + rollback", "#6a4ce2")}
NAME = {"N": "N no rejection", "R": "R reject, fixed T", "H": "H official", "S": "S support rule", "G6": "G6 rollback 1e-6",
        "G0": "G0 rollback tol 0", "C": "C rollback connectivity", "X": "X restart", "SG": "SG support + rollback"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999",
                     "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666"})

fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=150)
for a in NAME:
    ok = sum(r["arms"][a]["phys"]["verdict"] == "STABLE" and r["arms"][a]["end"] == "eos" for r in R) / n * 100
    cost = sum(r["arms"][a]["props"] for r in R) / n
    ax.scatter(cost, ok, s=70, color=GROUP[a][1], edgecolor="white", linewidth=2, zorder=3)
    lab = {"G6": "G6 / C / G0 rollback (same success)", "C": None, "G0": None}.get(a, NAME[a])
    off = {"G6": (-40, 10), "X": (-20, -14), "H": (-10, 8), "R": (7, -10)}.get(a, (7, -3))
    if lab:
        ax.annotate(lab, (cost, ok), xytext=off, textcoords="offset points", fontsize=8.5, color="#191919")
ax.set_xscale("log")
ax.set_xlim(90, 1600)
ax.set_xlabel("mean brick proposals per prompt (log scale)")
ax.set_ylabel("final structure STABLE and ended by EOS (%)")
ax.set_ylim(0, 105)
ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
seen = {}
for a, (g, c) in GROUP.items():
    seen.setdefault(g, c)
for g, c in seen.items():
    ax.scatter([], [], color=c, label=g, s=50)
ax.legend(frameon=False, fontsize=8.5, loc="lower right")
ax.set_title(f"Quality vs. sampling cost, official BrickGPT, {n} unseen test prompts", fontsize=10.5, loc="left", color="#191919")
fig.tight_layout()
fig.savefig("fig_cost_quality.png")

fig, ax = plt.subplots(figsize=(6.4, 2.6), dpi=150)
cats = [("stable", "#257de0"), ("floating brick", "#f47230"), ("disconnected", "#f2a600"), ("forces only", "#ec4647")]
cnt = dict.fromkeys([c for c, _ in cats], 0)
for r in R:
    p = r["arms"]["H"]["phys"]
    cnt["stable" if p["verdict"] == "STABLE" else "floating brick" if p.get("floating") else "disconnected" if not p.get("conn") else "forces only"] += 1
left = 0
for c, col in cats:
    ax.barh(0, cnt[c], left=left, color=col, edgecolor="white", linewidth=2, height=0.5)
    if cnt[c]:
        ax.text(left + cnt[c] / 2, 0, f"{c}\n{cnt[c]}", ha="center", va="center", fontsize=8.5, color="white" if c != "disconnected" else "#191919")
    left += cnt[c]
ax.set_yticks([])
ax.set_xlim(0, n)
ax.set_xlabel("prompts")
ax.set_title("Official sampler (H) first pass: why structures fail", fontsize=10.5, loc="left")
fig.tight_layout()
fig.savefig("fig_failure_types.png")
print("ok", cnt)
