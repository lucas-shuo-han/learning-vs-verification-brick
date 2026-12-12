"""BC-002 figures: prefix_vs_full.png and failure_mechanisms.png. English labels, data-driven."""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import bc002_lib as L

plt.rcParams.update({"figure.dpi": 160, "font.size": 9, "axes.grid": True,
                     "grid.alpha": 0.25, "axes.spines.top": False, "axes.spines.right": False})
A = json.load(open(L.HERE / "fallback_audit.json", encoding="utf-8"))
AD = json.load(open(L.HERE / "addendum.json", encoding="utf-8"))
GREEN, RED, ORANGE, GREY, BLUE = "#27ae60", "#c0392b", "#e67e22", "#7f8c8d", "#2980b9"


def fig_prefix_vs_full():
    fig, ax = plt.subplots(1, 2, figsize=(10.2, 3.4), gridspec_kw={"width_ratios": [1.15, 1]})
    # left: validity of the three variants
    labels = ["Prefix only\n(budget ran out)", "Full\n(prefix+fallback)", "Stop at 1st\nillegal brick"]
    main = [A["T3_frozen_main"]["A_valid_pct"], A["T3_frozen_main"]["B_valid_pct"], A["T3_stop_main"]["S_valid_pct"]]
    allr = [A["T3_frozen_all"]["A_valid_pct"], A["T3_frozen_all"]["B_valid_pct"], A["T3_stop_all"]["S_valid_pct"]]
    x = range(3)
    b1 = ax[0].bar([i - 0.2 for i in x], main, 0.4, color=[GREY, RED, GREEN], label="175 structures with a prefix")
    b2 = ax[0].bar([i + 0.2 for i in x], allr, 0.4, color=[GREY, RED, GREEN], alpha=0.45, hatch="//",
                   label="all 355 fallback structures")
    for bars, vals in ((b1, main), (b2, allr)):
        for b, v in zip(bars, vals):
            ax[0].text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}%", ha="center", fontsize=7)
    ax[0].set_xticks(list(x)); ax[0].set_xticklabels(labels, fontsize=7.5)
    ax[0].set_ylabel("% Gurobi-valid (frozen protocol)"); ax[0].set_ylim(0, 100)
    ax[0].text(0.02, 0.97, "solid = 175 structures with a prefix (real budget/step-cap fallback)\n"
                           "hatched = all 355 (adds the 180 B=0 runs, whose prefix is empty)",
               transform=ax[0].transAxes, fontsize=6.4, va="top", color="#333333")
    ax[0].set_title("Same protocol, three truncations of the same sample", fontsize=9)

    # right: per-layer pass rates
    lay = A["T3_layers_main"]["pct"]
    keys = ["r1", "r2", "r3", "r4", "check_ok"]
    names = ["R1\nformat/bounds\n/collision", "R2\nbelow-support", "R3\nfloating", "R4\ngrounded", "check()\nverdict"]
    w = 0.38
    ax[1].bar([i - w / 2 for i in range(5)], [lay["A"][k] for k in keys], w, color=GREY, label="prefix only")
    ax[1].bar([i + w / 2 for i in range(5)], [lay["B"][k] for k in keys], w, color=RED, label="full")
    for i, k in enumerate(keys):
        ax[1].text(i - w / 2, lay["A"][k] + 1.5, f"{lay['A'][k]:.0f}", ha="center", fontsize=6.8)
        ax[1].text(i + w / 2, lay["B"][k] + 1.5, f"{lay['B'][k]:.0f}", ha="center", fontsize=6.8)
    ax[1].set_xticks(range(5)); ax[1].set_xticklabels(names, fontsize=6.6)
    ax[1].set_ylabel("% of the 175 structures passing"); ax[1].set_ylim(0, 108)
    ax[1].legend(fontsize=7, frameon=False)
    ax[1].set_title("Every layer, not just Gurobi", fontsize=9)
    fig.tight_layout(); fig.savefig(L.HERE / "prefix_vs_full.png"); plt.close(fig)


def fig_mechanisms():
    fig, ax = plt.subplots(1, 3, figsize=(11.0, 3.3), gridspec_kw={"width_ratios": [1, 1, 1.15]})
    # A: FIB type
    f = A["T4_fib"]["main"]["counts"]; fb = A["T4_fib"]["B0"]["counts"]
    order = ["unsupported", "collision", "out_of_bounds", "(none)"]
    cols = [RED, ORANGE, BLUE, GREY]
    w = 0.38
    ax[0].bar([i - w / 2 for i in range(4)], [f.get(k, 0) for k in order], w, color=cols, label="175 with a prefix")
    ax[0].bar([i + w / 2 for i in range(4)], [fb.get(k, 0) for k in order], w, color=cols, alpha=0.45, hatch="//",
              label="180 B=0 (no prefix)")
    for i, k in enumerate(order):
        ax[0].text(i - w / 2, f.get(k, 0) + 2, str(f.get(k, 0)), ha="center", fontsize=6.8)
        ax[0].text(i + w / 2, fb.get(k, 0) + 2, str(fb.get(k, 0)), ha="center", fontsize=6.8)
    ax[0].set_xticks(range(4)); ax[0].set_xticklabels(["below-\nsupport", "collision", "out of\nbounds", "none"], fontsize=7)
    ax[0].set_ylabel("structures"); ax[0].legend(fontsize=6.6, frameon=False)
    ax[0].set_title("Type of the FIRST illegal fallback brick", fontsize=9)

    # B: first suffix brick vs the rejects of the last step
    c = AD["first_suffix_vs_last_rejects"]["counts"]
    ord2 = [("identical_string", "same brick the\nchecker just rejected", RED),
            ("same_xyz_diff_size", "same x,y,z,\ndifferent size", ORANGE),
            ("different_region", "different\nregion", GREY)]
    v = [c.get(k, 0) for k, _, _ in ord2]
    b = ax[1].bar(range(3), v, color=[cc for _, _, cc in ord2])
    for bb, x in zip(b, v):
        ax[1].text(bb.get_x() + bb.get_width() / 2, x + 2, f"{x}\n{100*x/sum(v):.0f}%", ha="center", fontsize=7)
    ax[1].set_xticks(range(3)); ax[1].set_xticklabels([k[1] for k in ord2], fontsize=6.8)
    ax[1].set_ylim(0, max(v) * 1.28); ax[1].set_ylabel("structures (of 175)")
    ax[1].set_title("First fallback brick = the vetoed placement", fontsize=9)

    # C: composition of the suffix
    m = A["T4_suffix_effects"]["main"]
    keys = [("collide_pct", "collision", ORANGE), ("out_of_bounds_pct", "out of bounds", BLUE),
            ("unsupported_pct", "below-support", RED), ("floating_in_final_pct", "floating", "#8e44ad"),
            ("ungrounded_at_insert_pct", "not grounded\nat insert", GREY)]
    b = ax[2].barh([k[1] for k in keys], [m[k[0]] for k in keys], color=[k[2] for k in keys])
    for i, k in enumerate(keys):
        ax[2].text(m[k[0]] + 1, i, f"{m[k[0]]:.1f}%", va="center", fontsize=7)
    ax[2].set_xlim(0, 100); ax[2].set_xlabel("% of the 32411 fallback bricks")
    ax[2].tick_params(axis="y", labelsize=7)
    ax[2].set_title("What the unchecked bricks violate", fontsize=9)
    fig.tight_layout(); fig.savefig(L.HERE / "failure_mechanisms.png"); plt.close(fig)


if __name__ == "__main__":
    fig_prefix_vs_full(); fig_mechanisms()
    print("ok")
