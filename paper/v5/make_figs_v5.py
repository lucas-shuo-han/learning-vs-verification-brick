"""Generate all V5 paper, poster, and contact-sheet figures from frozen artifacts.

Run from repo root:
    python paper/v5/make_figs_v5.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Patch, Rectangle
from matplotlib.ticker import FuncFormatter
from PIL import Image

import figkit as K

H = Path(__file__).resolve().parent
ROOT = H.parents[1]
R3 = ROOT / "results" / "v3"
OUT = H / "figs"
OUT.mkdir(parents=True, exist_ok=True)

W_FULL = getattr(K, "W_FULL", 6.8)
FS_TITLE = 7.6
FS_LABEL = 6.6
FS_ANNOT = 5.9

# Restrained Nature-family low-saturation palette
C_NAVY = "#2B5B84"
C_TERRA = "#C86D51"
C_SAGE = "#4E9A81"
C_PLUM = "#7B6D8D"
C_WARN = "#B83B4A"
C_INK = "#1F242B"
C_SLATE = "#555555"


def fmt_signed(val: float, decimals: int = 1) -> str:
    sign = "+" if val >= 0 else "\u2212"
    return f"{sign}{abs(val):.{decimals}f}"


def fmt_ci(lo: float, hi: float, decimals: int = 1) -> str:
    def _n(v: float) -> str:
        return f"\u2212{abs(v):.{decimals}f}" if v < 0 else f"{v:.{decimals}f}"
    return f"[{_n(lo)}, {_n(hi)}]"


def style_axes(ax, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(C_SLATE)
    ax.spines["bottom"].set_color(C_SLATE)
    ax.spines["left"].set_linewidth(0.6)
    ax.spines["bottom"].set_linewidth(0.6)
    ax.tick_params(colors=C_SLATE, labelsize=FS_LABEL, width=0.6, length=2.5)
    if grid_axis:
        ax.grid(axis=grid_axis, color="#F0EFEA", lw=0.45, zorder=0)
        ax.set_axisbelow(True)


def save(fig, name: str):
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}", dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)


def boot_mean_ci(arr_2d: np.ndarray, n_boot: int = 10000, seed: int = 0) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    n = len(arr_2d)
    m = float(np.mean(arr_2d))
    idx = rng.integers(0, n, size=(n_boot, n))
    samples = np.mean(arr_2d[idx], axis=1)
    lo, hi = np.percentile(samples, [2.5, 97.5])
    return m, float(lo), float(hi)


def boot_diff_ci(a: np.ndarray, b: np.ndarray, n_boot: int = 10000, seed: int = 0) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    n = len(a)
    d = float(np.mean(a - b))
    idx = rng.integers(0, n, size=(n_boot, n))
    samples = np.mean(a[idx] - b[idx], axis=1)
    lo, hi = np.percentile(samples, [2.5, 97.5])
    return d, float(lo), float(hi)


# ------------------------------------------------------------------ F1: Gold example + Pipeline
def fig1():
    ex = json.loads((H / "figs_data" / "gold_example.json").read_text(encoding="utf-8"))
    br = K.parse(ex["bricks"])
    n = len(br)
    occ = set()
    viol = []
    for idx, (h, w, x, y, z) in enumerate(br):
        cells = [(xx, yy, z) for xx in range(x, x + h) for yy in range(y, y + w)]
        if z > 0 and not any((xx, yy, z - 1) in occ for xx, yy, _ in cells):
            viol.append(idx)
        occ.update(cells)
    v = viol[0]
    t_conn = next(t for t in range(v + 1, n + 1) if K.components(br[:t])[0][v] in K.components(br[:t])[1])

    xs_ = [b[2] for b in br] + [b[2] + b[0] for b in br]
    ys_ = [b[3] for b in br] + [b[3] + b[1] for b in br]
    z_top = max(b[4] + 1 for b in br)
    PLATE = (min(xs_) - 1, min(ys_) - 1, max(xs_) + 1, max(ys_) + 1)
    c30, s30 = np.cos(np.pi / 6), np.sin(np.pi / 6)
    XL = ((PLATE[0] - PLATE[3]) * c30 - 0.3, (PLATE[2] - PLATE[1]) * c30 + 0.3)
    YL = (-(PLATE[2] + PLATE[3]) * s30 - 0.3, z_top * 1.2 - (PLATE[0] + PLATE[1]) * s30 + 0.8)

    fig = plt.figure(figsize=(W_FULL, 2.7))
    fig.text(0.01, 0.96, "(a) Valid training target: why a local support rule rejects an intermediate span",
             fontsize=FS_TITLE, fontweight="bold", color=C_INK, va="top")

    stages = [
        (f"1. Bricks 1–{v}: legs", v, {}, "Supported from below.", C_INK),
        (f"2. Brick {v+1}: span", v + 1, {v: C_WARN}, "No voxel below.\nLocal rule: REJECT", C_WARN),
        (f"3. Brick {t_conn} pins it", t_conn, {v: C_WARN, t_conn - 1: C_NAVY}, f"Brick {v+1} now\nground-connected.", C_NAVY),
        (f"4. Finished ({n} bricks)", n, {}, "Stable, one piece.\nTraining target (valid).", C_INK),
    ]
    gs = fig.add_gridspec(1, 4, left=0.01, right=0.99, top=0.86, bottom=0.40, wspace=0.12)
    axes = []
    for k, (hd, t, hl, note, nc) in enumerate(stages):
        ax = fig.add_subplot(gs[0, k])
        axes.append(ax)
        K.render(ax, br[:t], colors=[hl.get(i, K.CLAY) for i in range(t)], plate=PLATE)
        ax.set_xlim(*XL)
        ax.set_ylim(*YL)
        ax.text(0.02, 1.03, hd, transform=ax.transAxes, fontsize=FS_ANNOT + 0.3, fontweight="bold", va="bottom", color=C_INK)
        ax.text(0.02, -0.04, note, transform=ax.transAxes, fontsize=FS_ANNOT, va="top", color=nc, linespacing=1.2)
    for k in range(3):
        x0, x1 = axes[k].get_position().x1, axes[k + 1].get_position().x0
        pad_a = 0.15 * (x1 - x0)
        fig.add_artist(FancyArrowPatch((x0 + pad_a, 0.63), (x1 - pad_a, 0.63),
                                       transform=fig.transFigure, arrowstyle="-|>", mutation_scale=7, color=K.FAINT, lw=0.75))

    fig.text(0.01, 0.27, "(b) Evaluation pipeline (generator weights, inference correction, and decoupled equilibrium / semantics)",
             fontsize=FS_TITLE, fontweight="bold", color=C_INK, va="top")
    fig.add_artist(Rectangle((0.01, 0.02), 0.98, 0.20, transform=fig.transFigure, fc="#F7F6F2", ec="#DFDDD6", lw=0.55))
    boxes = [
        (0.025, 0.18, "Text Prompt\n(21 ShapeNet classes)", "#FFFFFF"),
        (0.24, 0.20, "Generator Weights\n(Qwen SFT ep1/ep5\nor fixed BrickGPT)", "#FFFFFF"),
        (0.475, 0.22, "Inference Correction\n(Budget B=0..50 or\nBrickGPT mechanisms)", "#FAF4EE"),
        (0.73, 0.245, "Final Evaluation\nPhysics (P-frozen Gurobi)\n+ Semantics (CLIP / VLM)", "#EFF4F8"),
    ]
    for x, w, txt, fc in boxes:
        fig.add_artist(FancyBboxPatch((x, 0.04), w, 0.16, boxstyle="round,pad=0.0,rounding_size=0.012",
                                      transform=fig.transFigure, fc=fc, ec="#B8B5AD", lw=0.65))
        fig.text(x + w / 2, 0.12, txt, ha="center", va="center", fontsize=FS_ANNOT, color=C_INK, linespacing=1.2)
    for (xa, wa, _, _), (xb, _, _, _) in zip(boxes[:-1], boxes[1:]):
        fig.add_artist(FancyArrowPatch((xa + wa + 0.004, 0.12), (xb - 0.004, 0.12),
                                       transform=fig.transFigure, arrowstyle="-|>", mutation_scale=7, color=C_SLATE, lw=0.75))
    save(fig, "fig1_pipeline")


# ------------------------------------------------------------------ F2: E1 Training & Retrospective Val Loss
def fig2():
    trows = list(csv.DictReader((R3 / "loss" / "train_loss_E1.tsv").open(encoding="utf-8"), delimiter="\t"))
    steps = np.array([int(r["step"]) for r in trows])
    tloss = np.array([float(r["loss"]) for r in trows])
    vdata = json.loads((R3 / "val_loss_E1.json").read_text(encoding="utf-8"))
    v_steps = [0, 237, 474, 1185]
    v_vals = [
        vdata["base"]["loss"],
        vdata["adapters"]["ep1"]["loss"],
        vdata["adapters"]["ep2"]["loss"],
        vdata["adapters"]["ep5"]["loss"],
    ]
    v_labels = [f"base\n{v_vals[0]:.3f}", f"ep1\n{v_vals[1]:.3f}", f"ep2\n{v_vals[2]:.3f}", f"ep5\n{v_vals[3]:.3f}"]

    fig, ax = plt.subplots(figsize=(4.8, 2.25))
    style_axes(ax)
    ax.plot(steps, tloss, color=C_NAVY, lw=1.25, label="Training loss (118 logged steps)")
    ax.scatter(v_steps, v_vals, color=C_TERRA, edgecolor="white", linewidth=0.7, s=38, zorder=5,
               label="Retrospective held-out loss (n=174, markers only)")

    ax.text(v_steps[0] + 22, v_vals[0] + 0.006, v_labels[0], ha="left", va="bottom", fontsize=FS_ANNOT, color=C_INK, fontweight="bold")
    ax.text(v_steps[1], v_vals[1] - 0.018, v_labels[1], ha="center", va="top", fontsize=FS_ANNOT, color=C_INK, fontweight="bold")
    ax.text(v_steps[2], v_vals[2] - 0.018, v_labels[2], ha="center", va="top", fontsize=FS_ANNOT, color=C_INK, fontweight="bold")
    ax.text(v_steps[3] - 12, v_vals[3] + 0.022, v_labels[3], ha="right", va="bottom", fontsize=FS_ANNOT, color=C_INK, fontweight="bold")

    ax.axvline(237, color="#D4D2CC", ls="--", lw=0.6)
    ax.axvline(1185, color="#D4D2CC", ls="--", lw=0.6)
    ax.text(248, 0.37, "ep1 (5.14M tok)", fontsize=FS_ANNOT, color=K.MUTED, ha="left")
    ax.text(1173, 0.37, "ep5 (25.69M tok)", fontsize=FS_ANNOT, color=K.MUTED, ha="right")
    ax.set_xlabel("Optimizer step (effective batch 16, 3,789 structures)", fontsize=FS_LABEL, color=C_SLATE)
    ax.set_ylabel("Assistant-only cross-entropy", fontsize=FS_LABEL, color=C_SLATE)
    ax.set_xlim(-45, 1255)
    ax.set_ylim(0.14, 0.56)
    ax.legend(frameon=False, loc="upper right", fontsize=FS_ANNOT)
    fig.tight_layout()
    save(fig, "fig2_e1_loss")


# ------------------------------------------------------------------ F3: M1 3-panel (CI ribbons) + M2 strip
def fig3():
    ps_rows = list(csv.DictReader((R3 / "analysis" / "per_sample.tsv").open(encoding="utf-8"), delimiter="\t"))
    eval1_obs = list(csv.DictReader((R3 / "eval1_historical_reevaluation" / "per_observation_results.tsv").open(encoding="utf-8"), delimiter="\t"))
    corr_map = {r["raw_key"]: (r["p_frozen_verdict"] == "STABLE") for r in eval1_obs if r["source_exp"] == "V3_M1"}

    m1_rows = [r for r in ps_rows if r["exp"] == "m1"]
    m2_rows = [r for r in ps_rows if r["exp"] == "m2"]
    prompts_m1 = sorted({r["prompt"] for r in m1_rows})
    prompts_m2 = sorted({r["prompt"] for r in m2_rows})
    budgets = ["0", "1", "10", "50"]

    def get_m1_arrays(ckpt: str, B: str):
        pv, ps, pj = {p: [] for p in prompts_m1}, {p: [] for p in prompts_m1}, {p: [] for p in prompts_m1}
        for r in m1_rows:
            if r["ckpt"] == ckpt and r["budget"] == B:
                assert r["key"] in corr_map, f"Missing EVAL-1 verdict for {r['key']}"
                v = corr_map[r["key"]]
                s = (r["S_clip"] == "1")
                pv[r["prompt"]].append(1.0 if v else 0.0)
                ps[r["prompt"]].append(1.0 if s else 0.0)
                pj[r["prompt"]].append(1.0 if (v and s) else 0.0)
        return (
            np.array([np.mean(pv[p]) for p in prompts_m1]),
            np.array([np.mean(ps[p]) for p in prompts_m1]),
            np.array([np.mean(pj[p]) for p in prompts_m1]),
        )

    def get_m2_arrays(B: str):
        pv, ps, pj = {p: [] for p in prompts_m2}, {p: [] for p in prompts_m2}, {p: [] for p in prompts_m2}
        for r in m2_rows:
            if r["budget"] == B:
                v = (r["V"] == "1")
                s = (r["S_clip"] == "1")
                pv[r["prompt"]].append(1.0 if v else 0.0)
                ps[r["prompt"]].append(1.0 if s else 0.0)
                pj[r["prompt"]].append(1.0 if (v and s) else 0.0)
        return (
            np.array([np.mean(pv[p]) for p in prompts_m2]),
            np.array([np.mean(ps[p]) for p in prompts_m2]),
            np.array([np.mean(pj[p]) for p in prompts_m2]),
        )

    e1_0, e1_50 = get_m1_arrays("ep1", "0"), get_m1_arrays("ep1", "50")
    e5_0, e5_50 = get_m1_arrays("ep5", "0"), get_m1_arrays("ep5", "50")

    contrasts = [
        ("Verif. gain, 1-ep ($P$)", boot_diff_ci(e1_50[0], e1_0[0]), C_NAVY),
        ("Verif. gain, 5-ep ($P$)", boot_diff_ci(e5_50[0], e5_0[0]), C_TERRA),
        ("Interaction $I_P$ (5-ep $-$ 1-ep)", boot_diff_ci(e5_50[0] - e5_0[0], e1_50[0] - e1_0[0]), C_WARN),
        ("SFT gain at $B{=}0$ ($S_{\\mathrm{clip}}$)", boot_diff_ci(e5_0[1], e1_0[1]), C_TERRA),
        ("Interaction $I_J$ (valid & CLIP)", boot_diff_ci(e5_50[2] - e5_0[2], e1_50[2] - e1_0[2]), C_SLATE),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(W_FULL, 4.75), sharey=False)
    panel_axes = [axes[0, 0], axes[0, 1], axes[1, 0]]
    xs = np.arange(len(budgets))
    titles = ["(a) Physical validity $P$ (equilibrium)", "(b) Semantic proxy $S_{\\mathrm{clip}}$ (CLIP)", "(c) Joint $J_{\\mathrm{clip}}$ (valid & CLIP, zoomed)"]

    for panel_idx, ax in enumerate(panel_axes):
        style_axes(ax, "y")
        ax.axvline(0.5, color="#D8D6D0", ls=":", lw=0.75, zorder=1)
        for ckpt, col, marker, off, lab in [
            ("ep1", C_NAVY, "o", -0.07, "1-epoch SFT (90 prompts × 3 seeds)"),
            ("ep5", C_TERRA, "s", +0.02, "5-epoch SFT (90 prompts × 3 seeds)"),
        ]:
            ms, los, his = [], [], []
            for b in budgets:
                arr = get_m1_arrays(ckpt, b)[panel_idx]
                m, lo, hi = boot_mean_ci(arr)
                ms.append(m * 100)
                los.append((m - lo) * 100)
                his.append((hi - m) * 100)
            ax.errorbar(xs + off, ms, yerr=[los, his], fmt=f"-{marker}", color=col, lw=1.25, ms=3.8,
                        mfc=col, mec="white", mew=0.5, elinewidth=0.85, capsize=2.0, alpha=0.92, label=lab, zorder=4)

        m2_x, m2_m, m2_lo, m2_hi = [], [], [], []
        for xi, b in [(0, "0"), (3, "50")]:
            arr = get_m2_arrays(b)[panel_idx]
            m, lo, hi = boot_mean_ci(arr)
            m2_x.append(xi + 0.14)
            m2_m.append(m * 100)
            m2_lo.append((m - lo) * 100)
            m2_hi.append((hi - m) * 100)
        ax.errorbar(m2_x, m2_m, yerr=[m2_lo, m2_hi], fmt="D", color=C_SAGE, mfc="white", mew=1.0,
                    ms=3.7, elinewidth=0.85, capsize=2.0, alpha=0.9,
                    label="21-class rep., 5-ep (42×3, B∈{0,50} only)", zorder=5)

        ax.set_xticks(xs)
        ax.set_xticklabels([f"B={b}" for b in budgets], fontsize=FS_LABEL)
        ax.set_xlabel("Inference rejection budget B (discrete)", fontsize=FS_LABEL, color=C_SLATE)
        ax.set_title(titles[panel_idx], fontsize=FS_TITLE, fontweight="bold", loc="left", color=C_INK, pad=6)
        ax.set_ylim(-1.5, 62 if panel_idx < 2 else 12)
        ax.set_ylabel("Rate (%)", fontsize=FS_LABEL, color=C_SLATE)

    ax_d = axes[1, 1]
    style_axes(ax_d, "x")
    ax_d.axvline(0.0, color="#888888", ls="--", lw=0.85, zorder=1)
    ys_d = np.arange(len(contrasts))[::-1]
    for yp, (lab, (m, lo, hi), col) in zip(ys_d, contrasts):
        mp, lop, hip = m * 100, lo * 100, hi * 100
        ax_d.errorbar(mp, yp, xerr=[[mp - lop], [hip - mp]], fmt="o", color=col,
                      ms=4.3, lw=1.25, elinewidth=0.95, capsize=2.2, zorder=4)
        ax_d.text(mp, yp + 0.24, f"{fmt_signed(mp)} {fmt_ci(lop, hip)}",
                  ha="center", va="bottom", fontsize=FS_ANNOT, fontweight="bold", color=col)
    ax_d.set_yticks(ys_d)
    ax_d.set_yticklabels([c[0] for c in contrasts], fontsize=FS_ANNOT + 0.8)
    ax_d.set_xlim(-31, 55)
    ax_d.set_ylim(-0.6, len(contrasts) - 0.2)
    ax_d.set_xlabel("Effect size (percentage points, 95% CI)", fontsize=FS_LABEL, color=C_SLATE)
    ax_d.set_title("(d) Key paired contrasts (90 prompts)", fontsize=FS_TITLE, fontweight="bold", loc="left", color=C_INK, pad=6)

    handles, labels = panel_axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.01), ncol=3, fontsize=FS_ANNOT + 0.4)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    save(fig, "fig3_m1_m2")


# ------------------------------------------------------------------ F4: E1 Audit + dev30 Rule Ablation + Forest CI
def fig4():
    abl_rows = list(csv.DictReader((R3 / "physics_rule_ablation" / "per_sample.tsv").open(encoding="utf-8"), delimiter="\t"))
    prompts = sorted({r["prompt"] for r in abl_rows})
    assert len(prompts) == 30

    def cell(ckpt: str, cond: str):
        by_p = {p: [] for p in prompts}
        for r in abl_rows:
            if r["ckpt"] == ckpt and r["cond"] == cond:
                by_p[r["prompt"]].append(1.0 if r["V"] == "1" else 0.0)
        return np.array([np.mean(by_p[p]) for p in prompts])

    def cell_counts(ckpt: str, cond: str) -> tuple[int, int]:
        sub = [r for r in abl_rows if r["ckpt"] == ckpt and r["cond"] == cond]
        return sum(r["V"] == "1" for r in sub), len(sub)

    e1_b0, e1_on, e1_off = cell("ep1", "B0"), cell("ep1", "B50_sup"), cell("ep1", "B50_nosup")
    e5_b0, e5_on, e5_off = cell("ep5", "B0"), cell("ep5", "B50_sup"), cell("ep5", "B50_nosup")

    i_on_arr = (e5_on - e5_b0) - (e1_on - e1_b0)
    i_off_arr = (e5_off - e5_b0) - (e1_off - e1_b0)
    ion = boot_mean_ci(i_on_arr)
    ioff = boot_mean_ci(i_off_arr)
    di = boot_diff_ci(i_off_arr, i_on_arr)

    g100 = json.loads((R3 / "data_audit" / "gurobi100_recheck.json").read_text(encoding="utf-8"))
    n_g100_ok = sum(1 for r in g100["rows"] if r["verdict"] == "STABLE") if "rows" in g100 else 100
    n_g100_tot = len(g100["rows"]) if "rows" in g100 else 100

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(W_FULL, 2.75), gridspec_kw={"width_ratios": [1.08, 1.32, 1.05]})
    style_axes(ax1, "y")
    style_axes(ax2, "y")
    style_axes(ax3, "x")

    vals = [3260 / 3789 * 100, n_g100_ok / n_g100_tot * 100]
    ax1.bar([0, 1], vals, color=[C_WARN, C_NAVY], alpha=0.88, width=0.38)
    ax1.axhline(100, color="#D0CEC8", ls=":", lw=0.7)
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["Local\nviol.\n(3,789)", f"Equil.\nok\n({n_g100_tot})"], fontsize=FS_ANNOT - 0.3)
    ax1.set_xlim(-0.65, 1.65)
    ax1.set_ylim(0, 122)
    ax1.set_ylabel("Share (%)", fontsize=FS_LABEL, color=C_SLATE)
    ax1.set_title("(a) Target audit", fontsize=FS_TITLE, fontweight="bold", loc="left", color=C_INK, pad=5)
    ax1.text(0, vals[0] + 3, f"{vals[0]:.1f}%\n(3,260/3,789)", ha="center", va="bottom", fontsize=FS_ANNOT - 0.5, fontweight="bold", color=C_WARN)
    ax1.text(1, vals[1] + 3, f"{vals[1]:.0f}%\n({n_g100_ok}/{n_g100_tot})", ha="center", va="bottom", fontsize=FS_ANNOT - 0.5, fontweight="bold", color=C_NAVY)

    x = np.arange(3)
    conds = [("B=0", "B0", e1_b0, e5_b0), ("B=50\nON", "B50_sup", e1_on, e5_on), ("B=50\nOFF", "B50_nosup", e1_off, e5_off)]
    w = 0.30
    for idx, (lab, ck, a1, a5) in enumerate(conds):
        m1, lo1, hi1 = boot_mean_ci(a1)
        m5, lo5, hi5 = boot_mean_ci(a5)
        n1_ok, n1_tot = cell_counts("ep1", ck)
        n5_ok, n5_tot = cell_counts("ep5", ck)
        ax2.bar(idx - w / 2 - 0.02, m1 * 100, width=w, color=C_NAVY, alpha=0.88,
                yerr=[[(m1 - lo1) * 100], [(hi1 - m1) * 100]], capsize=1.8, error_kw=dict(lw=0.8, ecolor=C_INK),
                label="1-epoch (30×3)" if idx == 0 else None)
        ax2.bar(idx + w / 2 + 0.02, m5 * 100, width=w, color=C_TERRA, alpha=0.88,
                yerr=[[(m5 - lo5) * 100], [(hi5 - m5) * 100]], capsize=1.8, error_kw=dict(lw=0.8, ecolor=C_INK),
                label="5-epoch (30×3)" if idx == 0 else None)
        ax2.text(idx - w / 2 - 0.02, hi1 * 100 + 2, f"{n1_ok}/{n1_tot}", ha="center", va="bottom", fontsize=FS_ANNOT - 0.4, color=C_INK)
        ax2.text(idx + w / 2 + 0.02, hi5 * 100 + 2, f"{n5_ok}/{n5_tot}", ha="center", va="bottom", fontsize=FS_ANNOT - 0.4, color=C_INK)

    ax2.text(2.38, 60, "Rule OFF:\n110/180 floating", ha="right", va="top", fontsize=FS_ANNOT - 0.2, color=C_SLATE)
    ax2.set_xticks(x)
    ax2.set_xticklabels([c[0] for c in conds], fontsize=FS_ANNOT)
    ax2.set_ylim(0, 64)
    ax2.set_ylabel("Physical validity (%)", fontsize=FS_LABEL, color=C_SLATE)
    ax2.set_title("(b) 30-prompt rule ablation (dev)", fontsize=FS_TITLE, fontweight="bold", loc="left", color=C_INK, pad=14)
    ax2.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=2, fontsize=FS_ANNOT - 0.2)

    ax3.axvline(0, color="#999999", ls="--", lw=0.8, zorder=1)
    y_pos = np.array([2, 1, 0])
    stats_c = [ion, ioff, di]
    labs_c = ["$I_P$ (Rule ON)", "$I_P$ (Rule OFF)", "$\\Delta I_P$ (OFF$-$ON)"]
    cols_c = [C_TERRA, C_NAVY, C_SAGE]
    for yp, (m, lo, hi), col in zip(y_pos, stats_c, cols_c):
        m_pp, lo_pp, hi_pp = m * 100, lo * 100, hi * 100
        ax3.errorbar(m_pp, yp, xerr=[[m_pp - lo_pp], [hi_pp - m_pp]], fmt="o", color=col, ms=4.2, lw=1.25, capsize=2.2, zorder=4)
        ax3.text(m_pp, yp + 0.22, f"{fmt_signed(m_pp)} {fmt_ci(lo_pp, hi_pp)}", ha="center", va="bottom", fontsize=FS_ANNOT - 0.3, fontweight="bold", color=col)
    ax3.set_yticks(y_pos)
    ax3.set_yticklabels(labs_c, fontsize=FS_ANNOT)
    ax3.set_xlim(-42, 46)
    ax3.set_ylim(-0.55, 2.75)
    ax3.set_xlabel("Interaction contrast (pp, 95% CI)", fontsize=FS_LABEL, color=C_SLATE)
    ax3.set_title("(c) Interaction reversal", fontsize=FS_TITLE, fontweight="bold", loc="left", color=C_INK, pad=5)
    fig.tight_layout()
    save(fig, "fig4_audit_ablation")


# ------------------------------------------------------------------ F5: MECH-1 Trade-off
def fig5():
    rows = [json.loads(l) for l in (R3 / "mech1" / "main_final.jsonl").open(encoding="utf-8")]
    sem = json.loads((R3 / "mech1" / "sem" / "analysis_sem_final.json").read_text(encoding="utf-8"))
    arms = ["H", "G6", "S", "SG"]
    props_mean = [round(sum(r["arms"][a]["props"] for r in rows) / len(rows)) for a in arms]
    names = [
        f"H\nFirst-pass\n({props_mean[0]})",
        f"G6\nRollback\n({props_mean[1]})",
        f"S\nSupport\n({props_mean[2]})",
        f"SG\nSupp.+RB\n({props_mean[3]})",
    ]
    cols = [C_NAVY, C_SAGE, C_TERRA, C_PLUM]

    se_arr = {a: np.array([1.0 if (r["arms"][a]["phys"]["verdict"] == "STABLE" and r["arms"][a]["end"] == "eos") else 0.0 for r in rows]) for a in arms}
    arm_tab = sem["arm_table"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(W_FULL, 2.65))
    style_axes(ax1, "y")
    style_axes(ax2, "y")
    xs = np.arange(len(arms))

    se_stats = [boot_mean_ci(se_arr[a]) for a in arms]
    se_vals = [s[0] * 100 for s in se_stats]
    se_yerr = [[(s[0] - s[1]) * 100 for s in se_stats], [(s[2] - s[0]) * 100 for s in se_stats]]
    id_vals = [0.5 * (arm_tab[a]["claude.cls"] + arm_tab[a]["qwen.cls"]) * 100 for a in arms]
    ref_id = 0.5 * (arm_tab["REF"]["claude.cls"] + arm_tab["REF"]["qwen.cls"]) * 100
    w = 0.34
    ax1.bar(xs - w / 2, se_vals, width=w, color=cols, alpha=0.88, yerr=se_yerr, capsize=1.8, error_kw=dict(lw=0.8, ecolor=C_INK))
    ax1.bar(xs + w / 2, id_vals, width=w, color=cols, alpha=0.30, edgecolor=cols, lw=0.85, hatch="//")
    ax1.axhline(ref_id, color=K.MUTED, ls="--", lw=0.75)
    for i in range(len(arms)):
        ax1.text(xs[i] - w / 2, se_stats[i][2] * 100 + 2, f"{se_vals[i]:.0f}%", ha="center", va="bottom", fontsize=FS_ANNOT, fontweight="bold", color=C_INK)
        ax1.text(xs[i] + w / 2, id_vals[i] + 2, f"{id_vals[i]:.0f}%", ha="center", va="bottom", fontsize=FS_ANNOT, color=C_SLATE)
    ax1.set_xticks(xs)
    ax1.set_xticklabels(names, fontsize=FS_ANNOT)
    ax1.set_ylim(0, 120)
    ax1.set_ylabel("Rate (%)", fontsize=FS_LABEL, color=C_SLATE)
    ax1.set_title("(a) Stability (95% CI) vs. blind ID (n=60)", fontsize=FS_TITLE, fontweight="bold", loc="left", color=C_INK, pad=16)
    handles = [
        Patch(fc="#666666", alpha=0.88, label="Stable & EOS (%)"),
        Patch(fc="#666666", alpha=0.30, ec="#666666", hatch="//", label="Mean blind ID (%)"),
        Line2D([0], [0], color=K.MUTED, ls="--", lw=0.75, label=f"REF ID ({ref_id:.0f}%)"),
    ]
    ax1.legend(handles=handles, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.00), ncol=3, fontsize=FS_ANNOT - 0.2)

    paired = sem["paired"]
    comp_arms = ["G6", "S", "SG"]
    comp_cols = [C_SAGE, C_TERRA, C_PLUM]
    ax2.axhline(0.0, color="#999999", ls="--", lw=0.8, zorder=1)
    for idx, (a, col) in enumerate(zip(comp_arms, comp_cols)):
        m, lo, hi = paired[f"{a}-H.claude.alignment"]
        raw_m = arm_tab[a]["claude.alignment"]
        ax2.errorbar(idx, m, yerr=[[m - lo], [hi - m]], fmt="o", color=col, ms=4.5, lw=1.3, capsize=2.4, zorder=4)
        ax2.text(idx, hi + 0.04, f"{fmt_signed(m, 2)}\n(mean {raw_m:.2f})", ha="center", va="bottom", fontsize=FS_ANNOT, color=C_INK)
    ax2.text(2.38, 0.22, f"H baseline: {arm_tab['H']['claude.alignment']:.2f} | REF: {arm_tab['REF']['claude.alignment']:.2f}",
             ha="right", va="bottom", fontsize=FS_ANNOT - 0.2, color=K.MUTED)
    ax2.set_xticks(np.arange(len(comp_arms)))
    ax2.set_xticklabels([f"{a} \u2212 H" for a in comp_arms], fontsize=FS_LABEL)
    ax2.set_xlim(-0.5, 2.5)
    ax2.set_ylim(-0.92, 0.34)
    ax2.set_ylabel("Paired $\\Delta$ caption match (Rev. B, 95% CI)", fontsize=FS_LABEL, color=C_SLATE)
    ax2.set_title("(b) Paired semantic cost vs. H", fontsize=FS_TITLE, fontweight="bold", loc="left", color=C_INK, pad=16)
    fig.tight_layout()
    save(fig, "fig5_mech1")


# ------------------------------------------------------------------ F6: Delayed Replay (OFFLINE REPLAY ONLY)
def fig6():
    d = json.loads((R3 / "next" / "delayed.json").read_text(encoding="utf-8"))
    hs = [0, 1, 2, 3, 5]
    gold = [max(1e-3, 100 * d[str(h)]["gold"]["traj_veto_rate"]) for h in hs]
    fa = [max(1e-3, 100 * d[str(h)]["H"]["false_veto_bricks"] / (d[str(h)]["H"]["false_veto_bricks"] + d[str(h)]["H"]["catch_bricks"])) for h in hs]

    fig, ax = plt.subplots(figsize=(6.4, 2.95))
    style_axes(ax, "y")
    ax.plot(hs, gold, "-o", color=C_WARN, lw=1.35, ms=4.0, label="Gold train sequences vetoed (n=3,000)")
    ax.plot(hs, fa, "-s", color=C_NAVY, lw=1.35, ms=4.0, label="H-arm flagged bricks that later connect")
    ax.set_yscale("log")
    ax.set_xticks(hs)
    ax.set_xticklabels([f"h={h}" for h in hs], fontsize=FS_LABEL)
    ax.set_ylim(0.01, 180)
    ax.axhline(100, color="#D0CEC8", ls=":", lw=0.7)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{y:g}%" if y >= 1 else f"{y:.2g}%"))
    ax.set_ylabel("Rate (%, log scale)", fontsize=FS_LABEL, color=C_SLATE)
    ax.set_xlabel("Verification lag h (layers above brick z)", fontsize=FS_LABEL, color=C_SLATE)
    for h, g, f in zip(hs, gold, fa):
        if h <= 1:
            ax.text(h, g * 1.25, f"{g:.1f}%", ha="center", va="bottom", fontsize=FS_ANNOT, color=C_WARN)
            ax.text(h, f * 0.62, f"{f:.1f}%" if f < 10 else f"{f:.0f}%", ha="center", va="top", fontsize=FS_ANNOT, color=C_NAVY)
        elif h == 5:
            ax.text(h, g * 1.40, f"{g:.2f}%", ha="center", va="bottom", fontsize=FS_ANNOT, color=C_WARN)
            ax.text(h, f * 1.32, f"{f:.1f}%", ha="center", va="bottom", fontsize=FS_ANNOT, color=C_NAVY)
        else:
            ax.text(h, g * 0.58, f"{g:.2f}%", ha="center", va="top", fontsize=FS_ANNOT, color=C_WARN)
            ax.text(h, f * 1.32, f"{f:.1f}%", ha="center", va="bottom", fontsize=FS_ANNOT, color=C_NAVY)
    ax.set_title("Offline replay only (not tested as a live sampler)", fontsize=FS_TITLE, fontweight="bold", color=C_WARN, loc="left", pad=28)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0.0, 1.00), ncol=1, fontsize=FS_ANNOT)
    fig.tight_layout()
    save(fig, "fig6_delayed")


def make_contact_sheet():
    names = ["fig1_pipeline.png", "fig2_e1_loss.png", "fig3_m1_m2.png", "fig4_audit_ablation.png", "fig5_mech1.png", "fig6_delayed.png"]
    imgs = [Image.open(OUT / n).convert("RGB") for n in names]
    col_w = 1400
    resized = []
    for im in imgs:
        h = round(im.height * col_w / im.width)
        resized.append(im.resize((col_w, h), Image.Resampling.LANCZOS))
    pad = 36
    row_hs = [max(resized[2 * r].height, resized[2 * r + 1].height) for r in range(3)]
    canvas = Image.new("RGB", (2 * col_w + 3 * pad, sum(row_hs) + 4 * pad), (255, 255, 255))
    y = pad
    for r in range(3):
        canvas.paste(resized[2 * r], (pad, y))
        canvas.paste(resized[2 * r + 1], (2 * pad + col_w, y))
        y += row_hs[r] + pad
    canvas.save(OUT / "contact_sheet.png")


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    make_contact_sheet()
    print("Generated all 6 V5 figures + contact_sheet.png in", OUT)
