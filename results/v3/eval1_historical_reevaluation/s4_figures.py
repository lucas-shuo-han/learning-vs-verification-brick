"""EVAL-1 Phase 4: Generate 3 Core Report Figures + Bad-Case Atlas Montage.

Reads:
  - analysis_summary.json
  - historical_metric_comparison.tsv
  - bad_case_atlas/atlas_cases.tsv

Writes:
  - fig1_metric_reconciliation.png
  - fig2_r2_budget_ckpt_effects.png
  - fig3_phys_vs_clip_quadrants.png
  - bad_case_atlas/atlas_montage_quadrants.png
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import numpy as np

ROOT = Path((__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + ""))
OUT = ROOT / "results" / "v3" / "eval1_historical_reevaluation"
ATLAS = OUT / "bad_case_atlas"

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 8.5,
    "figure.dpi": 180,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def load_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def make_fig1(comp_rows: list[dict], summary: dict):
    by_name = {r["dataset"]: r for r in comp_rows}
    order = [
        ("A_BC002B_prefix", "BC-002B\nPrefix (175)"),
        ("A_BC002B_full", "BC-002B\nFull (175)"),
        ("B_BC002_stop_nonempty", "BC-002\nStop (175)"),
        ("B_Ablation_overall", "Ablation\nAll (540)"),
        ("D_SR001_demo_r5", "SR-001\nDemo r5 (10)"),
        ("D_SR001_ref20", "SR-001\nRef20 (20)"),
        ("E_V3_M1_overall", "V3_M1\nAll (2160)"),
        ("E_V3_M2_overall", "V3_M2\nAll (252)"),
        ("E_ref_brickgpt_90", "ref_brickgpt\n(90)"),
        ("E_V2_e90_r32t_270", "V2_e90\nr32t (270)"),
    ]
    labels = [lbl for k, lbl in order if k in by_name]
    rows = [by_name[k] for k, lbl in order if k in by_name]

    n_arr = np.array([int(r["n_total"]) for r in rows], dtype=float)
    st = np.array([int(r["p_frozen_stable_n"]) for r in rows], dtype=float) / n_arr * 100.0
    un = np.array([int(r["p_frozen_unstable_n"]) for r in rows], dtype=float) / n_arr * 100.0
    ind_pre = np.array([int(r["p_frozen_indet_precheck_n"]) for r in rows], dtype=float) / n_arr * 100.0
    ind_sol = np.array([int(r["p_frozen_indet_solver_n"]) for r in rows], dtype=float) / n_arr * 100.0
    hist = np.array([
        float(r["hist_rate"]) * 100.0 if r["hist_rate"] != "" else np.nan
        for r in rows
    ])
    poff = np.array([float(r["p_official_rate"]) * 100.0 for r in rows])

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12.5, 8.2), gridspec_kw={"height_ratios": [1.05, 1.0]})
    x = np.arange(len(rows))
    w = 0.27

    # Panel A: Historical vs P-frozen STABLE vs P-official-equiv STABLE
    b1 = ax1.bar(x - w, np.nan_to_num(hist, nan=0.0), width=w, color="#64748b", label="Historical Reported Validity")
    for i, val in enumerate(hist):
        if np.isnan(val):
            b1[i].set_alpha(0.15)
            ax1.text(x[i] - w, 2.5, "N/A", ha="center", va="bottom", fontsize=7.5, color="#64748b")
        else:
            ax1.text(x[i] - w, val + 1.2, f"{val:.1f}", ha="center", va="bottom", fontsize=7.5, color="#334155")

    b2 = ax1.bar(x, st, width=w, color="#16a34a", label="P-frozen STABLE (overall / N)")
    for i, val in enumerate(st):
        ax1.text(x[i], val + 1.2, f"{val:.1f}", ha="center", va="bottom", fontsize=7.5, color="#14532d", fontweight="bold")

    b3 = ax1.bar(x + w, poff, width=w, color="#2563eb", alpha=0.82, label="P-official-equiv STABLE (tol=0)")
    for i, val in enumerate(poff):
        ax1.text(x[i] + w, val + 1.2, f"{val:.1f}", ha="center", va="bottom", fontsize=7.5, color="#1e3a8a")

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("Validity / Stability Rate (%)")
    ax1.set_ylim(0, 122)
    ax1.set_title("A. Historical Reported Validity vs P-frozen vs P-official-equiv Across Audited Cohorts", fontweight="bold", loc="left")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, 1.01), ncol=3, frameon=False)
    ax1.grid(axis="y", linestyle="--", alpha=0.3)

    # Panel B: 3-state decomposition under P-frozen
    ax2.bar(x, st, width=0.58, color="#16a34a", label="STABLE")
    ax2.bar(x, un, bottom=st, width=0.58, color="#dc2626", label="UNSTABLE")
    ax2.bar(x, ind_pre, bottom=st + un, width=0.58, color="#f59e0b", label="INDETERMINATE (Precheck invalid geom)")
    ax2.bar(x, ind_sol, bottom=st + un + ind_pre, width=0.58, color="#7c3aed", label="INDETERMINATE (Solver non-OPTIMAL)")

    for i in range(len(rows)):
        if st[i] >= 8:
            ax2.text(x[i], st[i] / 2, f"{st[i]:.1f}%", ha="center", va="center", fontsize=8, color="white", fontweight="bold")
        if un[i] >= 8:
            ax2.text(x[i], st[i] + un[i] / 2, f"{un[i]:.1f}%", ha="center", va="center", fontsize=8, color="white", fontweight="bold")
        if ind_pre[i] >= 8:
            ax2.text(x[i], st[i] + un[i] + ind_pre[i] / 2, f"{ind_pre[i]:.1f}%", ha="center", va="center", fontsize=8, color="#1f2937", fontweight="bold")
        if ind_sol[i] >= 2:
            ax2.text(x[i], 101.5, f"sol:{int(rows[i]['p_frozen_indet_solver_n'])}", ha="center", va="bottom", fontsize=7.5, color="#5b21b6")

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels)
    ax2.set_ylabel("Share of Cohort (%)")
    ax2.set_ylim(0, 110)
    ax2.set_title("B. P-frozen Three-State Outcome Decomposition (STABLE / UNSTABLE / INDETERMINATE)", fontweight="bold", loc="left")
    ax2.legend(loc="upper right", ncol=2, frameon=False)
    ax2.grid(axis="y", linestyle="--", alpha=0.3)

    n_dis = summary.get("official_vs_frozen_disagreements_total", "?")
    n_nonopt = summary.get("solver_non_optimal_structs_total", "?")
    fig.suptitle(
        f"EVAL-1 Metric Reconciliation | Unique boundary flips (P-official vs P-frozen): {n_dis}, Solver non-OPTIMAL structs: {n_nonopt}",
        fontsize=12.5, fontweight="bold", y=0.99
    )
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(OUT / "fig1_metric_reconciliation.png", dpi=180)
    plt.close(fig)


def make_fig2(summary: dict):
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0))

    # Panel A: Q1 Ablation (ep1/ep5 x B0/B50_nosup/B50_sup) P-frozen vs CLIP
    ax = axes[0]
    abl = summary["ablation_cells"]
    conds = ["B0", "B50_nosup", "B50_sup"]
    cond_lbls = ["B0\n(No check)", "B50_nosup\n(R1 only)", "B50_sup\n(R1+R2)"]
    x = np.arange(len(conds))
    w = 0.34
    for j, (ckpt, col) in enumerate([("ep1", "#2563eb"), ("ep5", "#059669")]):
        means = [abl[f"{ckpt}_{c}"]["p_frozen"]["mean"] * 100 for c in conds]
        lo = [means[k] - abl[f"{ckpt}_{conds[k]}"]["p_frozen"]["ci_lo"] * 100 for k in range(3)]
        hi = [abl[f"{ckpt}_{conds[k]}"]["p_frozen"]["ci_hi"] * 100 - means[k] for k in range(3)]
        offset = -w / 2 if j == 0 else w / 2
        bars = ax.bar(x + offset, means, width=w, color=col, alpha=0.88, yerr=[lo, hi], capsize=4, label=f"{ckpt} P-frozen STABLE")
        for k, m in enumerate(means):
            ax.text(x[k] + offset, m + hi[k] + 1.5, f"{m:.1f}%", ha="center", va="bottom", fontsize=7.5, color=col, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(cond_lbls)
    ax.set_ylabel("Prompt-Clustered P-frozen STABLE (%)")
    ax.set_ylim(0, 108)
    ax.set_title("A. Q1: R2 Support Rule & Budget (dev30)", fontweight="bold", loc="left")
    ax.legend(loc="upper left", frameon=False)
    ax.grid(axis="y", linestyle="--", alpha=0.3)

    # Panel B: Q2 Budget Scaling on V3_M1 (90 prompts)
    ax = axes[1]
    m1 = summary["m1_cells"]
    budgets = ["B0", "B1", "B10", "B50"]
    bx = np.arange(len(budgets))
    series = [
        ("ep1", "p_frozen", "#2563eb", "-", "o", "ep1 P-frozen"),
        ("ep5", "p_frozen", "#059669", "-", "s", "ep5 P-frozen"),
        ("ep1", "clip", "#60a5fa", "--", "^", "ep1 CLIP Top-1"),
        ("ep5", "clip", "#34d399", "--", "d", "ep5 CLIP Top-1"),
        ("ep5", "joint", "#dc2626", "-.", "P", "ep5 Joint (STABLE&CLIP)"),
    ]
    for ckpt, metric, col, ls, mk, lbl in series:
        ys = np.array([m1[f"{ckpt}_{b}"][metric]["mean"] * 100 for b in budgets])
        ylo = ys - np.array([m1[f"{ckpt}_{b}"][metric]["ci_lo"] * 100 for b in budgets])
        yhi = np.array([m1[f"{ckpt}_{b}"][metric]["ci_hi"] * 100 for b in budgets]) - ys
        ax.errorbar(bx, ys, yerr=[ylo, yhi], color=col, linestyle=ls, marker=mk, capsize=3, linewidth=1.8, markersize=5, label=lbl)

    ax.set_xticks(bx)
    ax.set_xticklabels(budgets)
    ax.set_xlabel("Rejection Budget")
    ax.set_ylabel("Rate (% across 90 prompts)")
    ax.set_ylim(0, 75)
    ax.set_title("B. Q2: Budget Scaling in V3_M1 (eval90)", fontweight="bold", loc="left")
    ax.legend(loc="upper left", frameon=False, fontsize=7.5)
    ax.grid(axis="y", linestyle="--", alpha=0.3)

    # Panel C: Q3 Checkpoint Effect (ep5 - ep1) Paired Differences with 95% CIs
    ax = axes[2]
    q3 = summary["q3_ckpt"]
    items = [
        ("Abl B0: P-frozen", q3["abl_B0_ep5_vs_ep1_pfrozen"]),
        ("Abl B50_nosup: P-frozen", q3["abl_B50nosup_ep5_vs_ep1_pfrozen"]),
        ("Abl B50_sup: P-frozen", q3["abl_B50sup_ep5_vs_ep1_pfrozen"]),
        ("Abl B50_sup: CLIP", q3["abl_B50sup_ep5_vs_ep1_clip"]),
        ("M1 B0: P-frozen", q3["m1_B0_ep5_vs_ep1_pfrozen"]),
        ("M1 B50: P-frozen", q3["m1_B50_ep5_vs_ep1_pfrozen"]),
        ("M1 B50: CLIP", q3["m1_B50_ep5_vs_ep1_clip"]),
        ("M1 B50: Joint", q3["m1_B50_ep5_vs_ep1_joint"]),
    ]
    items = items[::-1]
    yy = np.arange(len(items))
    diffs = np.array([it[1]["diff"] * 100 for it in items])
    err_lo = diffs - np.array([it[1]["ci_lo"] * 100 for it in items])
    err_hi = np.array([it[1]["ci_hi"] * 100 for it in items]) - diffs
    cols = ["#059669" if it[1]["ci_lo"] > 0 else ("#dc2626" if it[1]["ci_hi"] < 0 else "#64748b") for it in items]

    ax.axvline(0.0, color="#111827", linestyle=":", linewidth=1.1)
    for idx in range(len(items)):
        ax.errorbar(diffs[idx], yy[idx], xerr=[[err_lo[idx]], [err_hi[idx]]], fmt="o", color=cols[idx], capsize=4, markersize=6, linewidth=1.8)
        ax.text(diffs[idx], yy[idx] + 0.22, f"{diffs[idx]:+.1f} pp", ha="center", va="bottom", fontsize=7.5, color=cols[idx], fontweight="bold")

    ax.set_yticks(yy)
    ax.set_yticklabels([it[0] for it in items], fontsize=8.5)
    ax.set_xlabel("Paired Difference (ep5 - ep1, pp)")
    ax.set_title("C. Q3: Epoch Effect (ep5 - ep1, 95% CI)", fontweight="bold", loc="left", fontsize=10.5)
    ax.grid(axis="x", linestyle="--", alpha=0.3)

    fig.suptitle("EVAL-1 Hypothesis Reconciliation: Support Rule (Q1), Rejection Budget (Q2), and Epoch (Q3)", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT / "fig2_r2_budget_ckpt_effects.png", dpi=180)
    plt.close(fig)


def make_fig3(summary: dict):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))

    # Panel A: BC-002B Prefix vs Full Quadrant Shares (175 pairs)
    q_pre = summary["q4_bc002b"]["quadrants_bc002b_prefix"]
    q_ful = summary["q4_bc002b"]["quadrants_bc002b_full"]
    cats = [
        ("STABLE|CLIP_OK", "#16a34a", "STABLE & CLIP OK"),
        ("STABLE|CLIP_FAIL", "#86efac", "STABLE & CLIP FAIL"),
        ("UNSTABLE|CLIP_OK", "#2563eb", "UNSTABLE & CLIP OK"),
        ("UNSTABLE|CLIP_FAIL", "#93c5fd", "UNSTABLE & CLIP FAIL"),
        ("INDETERMINATE|CLIP_OK", "#dc2626", "INDET (Invalid Geom) & CLIP OK"),
        ("INDETERMINATE|CLIP_FAIL", "#fca5a5", "INDET (Invalid Geom) & CLIP FAIL"),
    ]
    bars_x = np.array([0, 1])
    bottoms = np.zeros(2)
    for key, col, lbl in cats:
        vals = np.array([q_pre.get(key, 0), q_ful.get(key, 0)], dtype=float) / 175.0 * 100.0
        ax1.bar(bars_x, vals, bottom=bottoms, width=0.52, color=col, label=lbl, edgecolor="white", linewidth=0.6)
        for i in range(2):
            if vals[i] >= 4.0:
                tc = "white" if col in ("#16a34a", "#2563eb", "#dc2626") else "#1f2937"
                if vals[i] < 8.5:
                    ax1.text(bars_x[i], bottoms[i] + vals[i] / 2, f"{vals[i]:.1f}% ({int(round(vals[i]*1.75))})", ha="center", va="center", fontsize=7.5, color=tc, fontweight="bold")
                else:
                    ax1.text(bars_x[i], bottoms[i] + vals[i] / 2, f"{vals[i]:.1f}%\n({int(round(vals[i]*1.75))})", ha="center", va="center", fontsize=8, color=tc, fontweight="bold")
        bottoms += vals

    ax1.set_xticks(bars_x)
    ax1.set_xticklabels(["BC-002B Prefix\n(n=175)", "BC-002B Full w/ Fallback\n(n=175)"])
    ax1.set_ylabel("Share of 175 Paired Prompts (%)")
    ax1.set_ylim(0, 105)
    ax1.set_title("A. Q4: Fallback Shifts Mass into Precheck-INDET & CLIP_OK", fontweight="bold", loc="left")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, frameon=False, fontsize=8)
    ax1.grid(axis="y", linestyle="--", alpha=0.3)

    # Panel B: V3_M1 Physical vs Semantic Quadrants across all 8 cells (ep1/ep5 x B0/B1/B10/B50)
    q_cells = summary["quadrants_m1_by_cell"]
    cell_keys = [f"{ck}_{b}" for ck in ("ep1", "ep5") for b in ("B0", "B1", "B10", "B50")]
    cell_lbls = [f"{ck}\n{b}" for ck in ("ep1", "ep5") for b in ("B0", "B1", "B10", "B50")]
    cx = np.arange(len(cell_keys))
    bottoms = np.zeros(len(cell_keys))
    for key, col, lbl in cats:
        vals = np.array([q_cells[ck].get(key, 0) for ck in cell_keys], dtype=float) / 270.0 * 100.0
        ax2.bar(cx, vals, bottom=bottoms, width=0.62, color=col, label=lbl, edgecolor="white", linewidth=0.5)
        for i in range(len(cell_keys)):
            if vals[i] >= 5.5:
                tc = "white" if col in ("#16a34a", "#2563eb", "#dc2626") else "#1f2937"
                ax2.text(cx[i], bottoms[i] + vals[i] / 2, f"{vals[i]:.0f}%", ha="center", va="center", fontsize=7.5, color=tc, fontweight="bold")
        bottoms += vals

    ax2.set_xticks(cx)
    ax2.set_xticklabels(cell_lbls)
    ax2.set_ylabel("Share of Cell (%, n=270 each)")
    ax2.set_ylim(0, 105)
    ax2.set_title("B. V3_M1 Joint P-frozen x CLIP Quadrants (n=2,160)", fontweight="bold", loc="left")
    ax2.grid(axis="y", linestyle="--", alpha=0.3)

    fig.suptitle("EVAL-1 Physics vs Semantic Divergence Across BC-002B Fallback and V3_M1", fontsize=12, fontweight="bold", y=0.99)
    plt.tight_layout(rect=[0, 0.08, 1, 0.94])
    fig.savefig(OUT / "fig3_phys_vs_clip_quadrants.png", dpi=180)
    plt.close(fig)


def make_atlas_montage():
    atlas_tsv = ATLAS / "atlas_cases.tsv"
    if not atlas_tsv.exists():
        return
    rows = load_tsv(atlas_tsv)
    valid_rows = [r for r in rows if (ATLAS / r["atlas_png"]).exists()]
    if not valid_rows:
        return

    # Select up to 16 diverse representative cases (2 per bucket max)
    chosen = []
    seen_buckets = {}
    for r in valid_rows:
        b = r["category_bucket"]
        seen_buckets[b] = seen_buckets.get(b, 0) + 1
        if seen_buckets[b] <= 2 or b == "SR001_demo_reconciliation":
            chosen.append(r)
        if len(chosen) >= 16:
            break

    cols = 4
    nrows = int(np.ceil(len(chosen) / cols))
    fig, axes = plt.subplots(nrows, cols, figsize=(15, 3.6 * nrows))
    axes_flat = np.atleast_1d(axes).ravel()
    for ax in axes_flat:
        ax.axis("off")

    for i, r in enumerate(chosen):
        ax = axes_flat[i]
        img = mpimg.imread(ATLAS / r["atlas_png"])
        ax.imshow(img)
        bshort = r["category_bucket"].replace("INDET_COLLISION_CLIP_OK_BC002B_full", "INDET+CLIP_OK").replace("FLOATING_HIST_BUT_PFROZEN_STABLE", "HIST_FLOAT->STABLE").replace("SR001_demo_reconciliation", "SR001_DEMO")
        poff_s = r["p_official_equiv"].replace("INDETERMINATE", "INDET")
        pfroz_s = r["p_frozen_verdict"].replace("INDETERMINATE", "INDET")
        title = (
            f"{r['atlas_id']} [{bshort}]\n"
            f"{r['label']} | nb={r['n_bricks']} | {r['cond']}\n"
            f"hist={r['hist_phys_ok'] or '?'} ({r['hist_phys_failure'] or 'ok'}) | "
            f"Pfroz={pfroz_s} | Poff={poff_s}\n"
            f"CLIP={r['hist_sem_correct'] or 'N/A'} ({r['hist_sem_top1'] or '-'})"
        )
        ax.set_title(title, fontsize=7.5, loc="left")

    fig.suptitle("EVAL-1 Representative Bad-Case & Reconciliation Atlas (Existing Frozen Renders)", fontsize=12, fontweight="bold", y=0.995)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(ATLAS / "atlas_montage_quadrants.png", dpi=160)
    plt.close(fig)


def main():
    summary = json.loads((OUT / "analysis_summary.json").read_text(encoding="utf-8"))
    comp_rows = load_tsv(OUT / "historical_metric_comparison.tsv")
    make_fig1(comp_rows, summary)
    make_fig2(summary)
    make_fig3(summary)
    make_atlas_montage()
    print("Generated fig1, fig2, fig3, and atlas_montage_quadrants.png!")


if __name__ == "__main__":
    main()
