"""BC-002B figure: fig_prefix_full_semantics.png (English labels, all numbers from semantic_analysis.json)."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
A = json.load(open(HERE / "semantic_analysis.json", encoding="utf-8"))
plt.rcParams.update({"figure.dpi": 160, "font.size": 9, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.spines.top": False, "axes.spines.right": False})
GREY, RED, GREEN, BLUE = "#7f8c8d", "#c0392b", "#27ae60", "#2980b9"


def fig():
    fig, ax = plt.subplots(2, 2, figsize=(10.4, 6.6))

    # A: accuracy with prompt-clustered CI
    b = A["bootstrap_prompt_level"]
    vals = [b["prefix_acc"][0], b["full_acc"][0]]
    lo = [b["prefix_acc"][0] - b["prefix_acc"][1], b["full_acc"][0] - b["full_acc"][1]]
    hi = [b["prefix_acc"][2] - b["prefix_acc"][0], b["full_acc"][2] - b["full_acc"][0]]
    bars = ax[0, 0].bar([0, 1], vals, 0.55, color=[GREY, RED], yerr=[lo, hi], capsize=6,
                        error_kw={"ecolor": "#2c3e50", "lw": 1.2})
    both = A["phys_sem_prefix"]["valid_correct"] / A["n_samples"] * 100
    ax[0, 0].axhline(both, ls="--", lw=1.2, color=GREEN)
    ax[0, 0].text(-0.42, both + 1.2, f"prefix physically valid AND correct: {both:.1f}% (9/175)",
                  ha="left", fontsize=7, color="#1e8449")
    for bar, v in zip(bars, vals):
        ax[0, 0].text(bar.get_x() + bar.get_width() / 2, v + 1.6, f"{v:.1f}%", ha="center", fontsize=8)
    ax[0, 0].set_xticks([0, 1]); ax[0, 0].set_xticklabels(["prefix only", "prefix + fallback"], fontsize=8)
    ax[0, 0].set_ylabel("CLIP top-1 == true label (%)"); ax[0, 0].set_ylim(0, 40)
    ax[0, 0].set_title("Semantic accuracy, prompt-clustered 95% CI", fontsize=9)

    # B: rank histogram
    rp = A["semantic"]["prefix_rank_hist"]; rf = A["semantic"]["full_rank_hist"]
    ks = [str(i) for i in range(1, 22)]
    w = 0.42
    ax[0, 1].bar([i - w / 2 for i in range(1, 22)], [rp.get(k, 0) for k in ks], w, color=GREY, label="prefix only")
    ax[0, 1].bar([i + w / 2 for i in range(1, 22)], [rf.get(k, 0) for k in ks], w, color=RED, label="prefix + fallback")
    ax[0, 1].set_xlabel("rank of the true class among 21 categories"); ax[0, 1].set_ylabel("samples")
    ax[0, 1].legend(fontsize=7, frameon=False)
    ax[0, 1].set_title(f"True-class rank (median {A['semantic']['prefix_rank_median']:.0f} -> "
                       f"{A['semantic']['full_rank_median']:.0f})", fontsize=9)

    # C: 2x2 semantic transition
    s = A["semantic_2x2"]
    m = np.array([[s["both_correct"], s["prefix_only"]], [s["full_only"], s["neither"]]])
    ax[1, 0].imshow(m, cmap="Blues", vmin=0, vmax=m.max())
    for i in range(2):
        for j in range(2):
            ax[1, 0].text(j, i, str(m[i, j]), ha="center", va="center", fontsize=15,
                          color="white" if m[i, j] > m.max() * 0.6 else "#222222")
    ax[1, 0].set_xticks([0, 1]); ax[1, 0].set_xticklabels(["full correct", "full wrong"], fontsize=8)
    ax[1, 0].set_yticks([0, 1]); ax[1, 0].set_yticklabels(["prefix\ncorrect", "prefix\nwrong"], fontsize=8)
    ax[1, 0].grid(False)
    ax[1, 0].set_title(f"Semantic transition (gained {s['full_only']}, lost {s['prefix_only']})", fontsize=9)

    # D: per category
    q = A["q4_by_category"]
    top = [k for k in list(q)[:10]]
    ax[1, 1].barh(range(len(top)), [q[k]["prefix_acc"] for k in top], 0.4, color=GREY, label="prefix only")
    ax[1, 1].barh([i + 0.42 for i in range(len(top))], [q[k]["full_acc"] for k in top], 0.4, color=RED,
                  label="prefix + fallback")
    ax[1, 1].set_yticks([i + 0.21 for i in range(len(top))])
    ax[1, 1].set_yticklabels([f"{k} (n={q[k]['n']})" for k in top], fontsize=7)
    ax[1, 1].invert_yaxis()
    ax[1, 1].set_xlabel("% correct"); ax[1, 1].set_xlim(0, 100)
    ax[1, 1].legend(fontsize=7, frameon=False, loc="lower right")
    ax[1, 1].set_title("Where the gain comes from", fontsize=9)

    fig.tight_layout()
    fig.savefig(HERE / "fig_prefix_full_semantics.png")
    print("ok")


if __name__ == "__main__":
    fig()
