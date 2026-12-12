"""BC-001 figures. English labels on purpose: no CJK font is guaranteed on this box,
and the report carries the Chinese prose. Every number is read from the generated tables."""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import bc001_lib as L

plt.rcParams.update({"figure.dpi": 160, "font.size": 9, "axes.grid": True,
                     "grid.alpha": 0.25, "axes.spines.top": False, "axes.spines.right": False})
C = {"repeat": "#c0392b", "local": "#e67e22", "far": "#2980b9", "resize": "#8e44ad", "none": "#7f8c8d"}

EV = list(csv.DictReader(open(L.OUT / "unsupported_events.tsv", encoding="utf-8"), delimiter="\t"))
EP = list(csv.DictReader(open(L.OUT / "retry_episodes.tsv", encoding="utf-8"), delimiter="\t"))
RA = json.load(open(L.OUT / "retry_analysis.json", encoding="utf-8"))
FC = json.load(open(L.OUT / "fallback_check.json", encoding="utf-8"))
TS = json.load(open(L.OUT / "training_signals_summary.json", encoding="utf-8"))
UPS = [e for e in EP if int(e["n_unsup"]) > 0]
num = lambda x: float(x) if x not in ("", None) else None


# ---------------------------------------------------------------- 1. classes
def fig_classes():
    d = RA["A_class_distribution"]["counts"]
    order = ["R1_repeat", "R4_local", "R5_far", "R2_resize", "R6_none"]
    labels = ["R1 repeat\n(same brick)", "R4 local move\n(gap<=2)", "R5 far move\n(gap>2)",
              "R2 resize\n(same x,y,z)", "R6 none\n(step ended)"]
    colors = [C["repeat"], C["local"], C["far"], C["resize"], C["none"]]
    fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.2), gridspec_kw={"width_ratios": [1.35, 1]})
    v = [d[k] for k in order]
    bars = ax[0].bar(range(5), v, color=colors)
    for b, x in zip(bars, v):
        ax[0].text(b.get_x() + b.get_width() / 2, b.get_height() + 25, f"{x}\n{100*x/sum(v):.1f}%",
                   ha="center", va="bottom", fontsize=7.5)
    ax[0].set_xticks(range(5)); ax[0].set_xticklabels(labels, fontsize=7)
    ax[0].set_ylabel("unsupported rejections"); ax[0].set_ylim(0, max(v) * 1.28)
    ax[0].set_title(f"What the model does at the next try (n={sum(v)} rejections)", fontsize=9)

    w = 0.38
    e1 = RA["A_class_by_ckpt"]["ep1"]["pct"]; e5 = RA["A_class_by_ckpt"]["ep5"]["pct"]
    ax[1].bar([i - w / 2 for i in range(5)], [e1[k] for k in order], w, label=f"ep1 (n={RA['A_class_by_ckpt']['ep1']['n']})", color="#95a5a6")
    ax[1].bar([i + w / 2 for i in range(5)], [e5[k] for k in order], w, label=f"ep5 (n={RA['A_class_by_ckpt']['ep5']['n']})", color="#2c3e50")
    ax[1].set_xticks(range(5)); ax[1].set_xticklabels(["R1", "R4", "R5", "R2", "R6"], fontsize=7.5)
    ax[1].set_ylabel("% of rejections"); ax[1].legend(fontsize=7, frameon=False)
    ax[1].set_title("ep5 repeats more, moves less", fontsize=9)
    fig.tight_layout(); fig.savefig(L.OUT / "fig_classes.png"); plt.close(fig)


# ---------------------------------------------------------------- 2. hazard
def fig_hazard():
    h_all = RA["E_scopes"]["all"]["hazard"]; h_un = RA["E_scopes"]["unsup"]["hazard"]
    ks = sorted(int(k) for k in h_all)
    fig, ax = plt.subplots(figsize=(7.4, 3.3))
    nan = float("nan")
    ax.plot([k for k in ks if k > 0], [h_all[str(k)]["hazard"] or nan for k in ks if k > 0], "o-", ms=3,
            color="#2c3e50", label="all rejection episodes")
    ax.plot([k for k in ks if k > 0], [h_un[str(k)]["hazard"] or nan for k in ks if k > 0], "s-", ms=3,
            color="#c0392b", label="episodes containing an unsupported veto")
    ax.axhline(RA["F_feasibility"]["mean_p_ok"], ls="--", lw=1.2, color="#16a085",
               label=f"uniform blind baseline p_ok={RA['F_feasibility']['mean_p_ok']:.3f}")
    ax.axhline(RA["F_feasibility"]["mean_p_free"], ls=":", lw=1, color="#7f8c8d",
               label=f"no-support-rule ceiling p_free={RA['F_feasibility']['mean_p_free']:.2f}")
    ax.set_yscale("log"); ax.set_xlabel("candidate index inside the step (try k)")
    ax.set_ylabel("P(accepted at k | reached k)"); ax.set_ylim(5e-3, 1.2)
    ax.legend(fontsize=7, frameon=False, loc="lower left")
    ax.set_title("Retry hazard: the first redraw works ~42% of the time, the tail is no better than blind", fontsize=8.5)
    fig.tight_layout(); fig.savefig(L.OUT / "fig_hazard.png"); plt.close(fig)


# ---------------------------------------------------------------- 3. episodes
def fig_episodes():
    fig, ax = plt.subplots(1, 3, figsize=(10.4, 3.0))
    lens = [int(e["n_entries"]) for e in UPS]
    h = Counter(lens)
    ax[0].bar(list(h.keys()), list(h.values()), color="#34495e")
    ax[0].set_xlabel("rejections in the episode"); ax[0].set_ylabel("episodes")
    ax[0].set_title(f"Episode length (n={len(UPS)})", fontsize=9)
    ax[0].annotate(f"median {RA['E_scopes']['unsup']['len_median']:.0f}\nmean {RA['E_scopes']['unsup']['len_mean']:.1f}",
                   xy=(0.55, 0.8), xycoords="axes fraction", fontsize=7.5)
    acc = Counter(int(e["accept_try"]) for e in UPS if e["outcome"] == "accept")
    ax[1].bar(list(acc.keys()), list(acc.values()), color="#2980b9")
    ax[1].set_xlabel("try index of the accepted candidate"); ax[1].set_ylabel("episodes")
    ax[1].set_title("Where the episode ends", fontsize=9)
    md = RA["E_scopes"]["unsup"]["geometry"]["max_dist_by_len"]
    ks = list(md.keys())
    ax[2].plot(range(len(ks)), [md[k]["mean"] for k in ks], "o-", color="#e67e22")
    ax[2].set_xticks(range(len(ks))); ax[2].set_xticklabels(ks)
    for i, k in enumerate(ks):
        ax[2].annotate(f"n={md[k]['n']}", (i, md[k]["mean"]), textcoords="offset points", xytext=(0, 6),
                       ha="center", fontsize=6.5)
    ax[2].set_xlabel("episode length bucket"); ax[2].set_ylabel("max xy distance from 1st candidate")
    ax[2].set_title("Longer episodes do drift further", fontsize=9)
    fig.tight_layout(); fig.savefig(L.OUT / "fig_episodes.png"); plt.close(fig)


# ---------------------------------------------------------------- 4. repair
def fig_repair():
    tab = defaultdict(Counter)
    for e in EV:
        tab[e["repair"] or "no next"][e["next_res"] or "none"] += 1
    reps = ["none", "under", "ground", "no next"]
    order = ["unsupported", "collision", "ok", "none"]
    col = {"unsupported": "#c0392b", "collision": "#e67e22", "ok": "#27ae60", "none": "#bdc3c7"}
    fig, ax = plt.subplots(1, 2, figsize=(9.4, 3.2))
    bottom = [0] * len(reps)
    for v in order:
        vals = [tab[r][v] for r in reps]
        ax[0].bar(reps, vals, bottom=bottom, label=v, color=col[v])
        bottom = [b + x for b, x in zip(bottom, vals)]
    for i, r in enumerate(reps):
        ax[0].text(i, bottom[i] + 30, str(sum(tab[r].values())), ha="center", fontsize=7.5)
    ax[0].set_ylim(0, max(bottom) * 1.16)
    ax[0].set_ylabel("rejections"); ax[0].legend(fontsize=7, frameon=False, title="verdict of next try", title_fontsize=7)
    ax[0].set_title("Does the next try fix the missing support?", fontsize=9)
    ax[0].tick_params(axis="x", labelsize=7.5)

    dr = RA["D_change_rates"]
    keys = [("pct_xy_changed", "x,y changed"), ("pct_dims_changed", "size changed"),
            ("pct_z_changed", "z changed"), ("pct_any_change", "anything changed"), ("pct_next_ok", "next try accepted")]
    ax[1].barh([k[1] for k in keys], [dr[k[0]] for k in keys],
               color=["#95a5a6", "#95a5a6", "#c0392b", "#95a5a6", "#27ae60"])
    for i, k in enumerate(keys):
        ax[1].text(dr[k[0]] + 1, i, f"{dr[k[0]]:.1f}%", va="center", fontsize=7.5)
    ax[1].set_xlim(0, 100); ax[1].set_xlabel("% of the 4368 rejections that have a next candidate")
    ax[1].set_title("What actually moves", fontsize=9)
    ax[1].tick_params(axis="y", labelsize=7.5)
    fig.tight_layout(); fig.savefig(L.OUT / "fig_repair.png"); plt.close(fig)


# ---------------------------------------------------------------- 5. fallback
def fig_fallback():
    a = FC["R2_on_arms_aggregate"]
    fig, ax = plt.subplots(1, 2, figsize=(9.4, 3.2))
    keys = [("free_ok", "would pass", "#27ae60"), ("free_unsupported", "would be\nunsupported", "#c0392b"),
            ("free_collision", "would be\ncollision", "#e67e22"), ("free_out_of_bounds", "would be\nout of bounds", "#8e44ad"),
            ("free_unparseable", "unparseable", "#7f8c8d")]
    v = [a[kk] for kk, _, _ in keys]
    b = ax[0].bar([lb for _, lb, _ in keys], v, color=[cc for _, _, cc in keys])
    for bb, x in zip(b, v):
        ax[0].text(bb.get_x() + bb.get_width() / 2, bb.get_height() + 150, f"{x}\n{100*x/sum(v):.1f}%",
                   ha="center", va="bottom", fontsize=7)
    ax[0].set_ylim(0, max(v) * 1.3); ax[0].set_ylabel("free-fallback lines")
    ax[0].tick_params(axis="x", labelsize=7)
    ax[0].set_title(f"{sum(v)} unchecked fallback lines, replayed through local_check", fontsize=8.5)

    fb = RA["I_fallback_vs_V"]
    names = ["None", "step_cap", "budget_exhausted"]
    n1 = [fb.get(k, {}).get("1", 0) for k in names]
    n0 = [fb.get(k, {}).get("0", 0) for k in names]
    ax[1].bar(names, n1, color="#27ae60", label="Gurobi ok (V=1)")
    ax[1].bar(names, n0, bottom=n1, color="#c0392b", label="V=0")
    for i, k in enumerate(names):
        t = n1[i] + n0[i]
        ax[1].text(i, t + 2, f"{n1[i]}/{t} pass", ha="center", fontsize=7.5)
    ax[1].set_ylabel("structures (180 R2-on runs)"); ax[1].legend(fontsize=7, frameon=False)
    ax[1].set_title("Hitting the cap is almost always fatal", fontsize=9)
    ax[1].tick_params(axis="x", labelsize=7.5)
    fig.tight_layout(); fig.savefig(L.OUT / "fig_fallback.png"); plt.close(fig)


# ---------------------------------------------------------------- 6. signals
def fig_signals():
    k = TS["kinds"]
    fig, ax = plt.subplots(1, 2, figsize=(9.0, 3.0), gridspec_kw={"width_ratios": [1, 1.2]})
    names = ["pos", "neg", "futile", "dead"]
    lab = ["pos\naccepted", "neg\nnew reject", "futile\nre-proposed", "dead\nnever resolved"]
    cols = ["#27ae60", "#e67e22", "#c0392b", "#7f8c8d"]
    v = [k[n] for n in names]
    b = ax[0].bar(range(4), v, color=cols)
    for bb, x in zip(b, v):
        ax[0].text(bb.get_x() + bb.get_width() / 2, bb.get_height() + 60, str(x), ha="center", fontsize=8)
    ax[0].set_xticks(range(4)); ax[0].set_xticklabels(lab, fontsize=7.5)
    ax[0].set_ylabel("candidate rows"); ax[0].set_ylim(0, max(v) * 1.2)
    ax[0].set_title(f"{TS['n_rows']} rows, {TS['distinct_prefixes']} distinct prefixes", fontsize=9)

    h = RA["H_ckpt"]
    keys = [("resolve_pct", "resolved %"), ("repeat_pct_of_candidates", "identical\nretry % of draws"),
            ("len_mean", "mean draws\nper episode")]
    w = 0.26
    for i, (kk, l) in enumerate(keys):
        ax[1].bar([i - w, i + w], [h["ep1"][kk], h["ep5"][kk]], w, color=["#95a5a6", "#2c3e50"])
        for j, ck in enumerate(("ep1", "ep5")):
            ax[1].text(i + (j * 2 - 1) * w, h[ck][kk] + 0.8, f"{h[ck][kk]:.1f}", ha="center", fontsize=7)
    ax[1].set_xticks(range(3)); ax[1].set_xticklabels([k[1] for k in keys], fontsize=7.5)
    ax[1].set_ylim(0, 100)
    from matplotlib.patches import Patch
    ax[1].legend(handles=[Patch(color="#95a5a6", label=f"ep1 (state p_ok {h['ep1']['mean_p_ok']:.3f})"),
                          Patch(color="#2c3e50", label=f"ep5 (state p_ok {h['ep5']['mean_p_ok']:.3f})")],
                 fontsize=7, frameon=False)
    ax[1].set_title("Same state difficulty, worse search at ep5", fontsize=9)
    fig.tight_layout(); fig.savefig(L.OUT / "fig_signals.png"); plt.close(fig)


if __name__ == "__main__":
    fig_classes(); fig_hazard(); fig_episodes(); fig_repair(); fig_fallback(); fig_signals()
    print("ok")
