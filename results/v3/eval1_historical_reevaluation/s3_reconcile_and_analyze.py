"""EVAL-1 Phase 3 & 4: Metric Reconciliation, Statistical Analysis, and Bad-Case Atlas Index.

Reads:
  - per_observation_results.tsv
  - per_structure_results.tsv
  - inventory_summary.json
  - results/v3/bc003_blind_semantic/BC003_OBSERVED_DECODED.tsv (P01..P09 only)

Writes:
  - historical_metric_comparison.tsv
  - analysis_summary.json
  - bad_case_atlas/atlas_cases.tsv
  - bad_case_atlas/atlas_manifest.json
"""
from __future__ import annotations

import csv
import json
import math
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path((__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + ""))
OUT = ROOT / "results" / "v3" / "eval1_historical_reevaluation"
ATLAS = OUT / "bad_case_atlas"
ATLAS.mkdir(parents=True, exist_ok=True)

PER_OBS_TSV = OUT / "per_observation_results.tsv"
PER_STRUCT_TSV = OUT / "per_structure_results.tsv"

N_BOOT = 10000
BOOT_SEED = 42


def prompt_clustered_boot_mean(prompt_vals: list[float], n_boot: int = N_BOOT, seed: int = BOOT_SEED):
    """Mean and 95% percentile bootstrap CI over independent prompt clusters."""
    arr = np.asarray(prompt_vals, dtype=float)
    n = len(arr)
    if n == 0:
        return None, None, None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boots = arr[idx].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(arr.mean()), float(lo), float(hi)


def prompt_clustered_boot_diff(vals_a: dict[str, float], vals_b: dict[str, float], n_boot: int = N_BOOT, seed: int = BOOT_SEED):
    """Paired difference (A - B) across common prompt IDs with 95% bootstrap CI."""
    prompts = sorted(set(vals_a.keys()) & set(vals_b.keys()))
    if not prompts:
        return {"n_prompts": 0, "mean_a": None, "mean_b": None, "diff": None, "ci_lo": None, "ci_hi": None}
    a = np.array([vals_a[p] for p in prompts], dtype=float)
    b = np.array([vals_b[p] for p in prompts], dtype=float)
    d = a - b
    n = len(prompts)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot_d = d[idx].mean(axis=1)
    lo, hi = np.percentile(boot_d, [2.5, 97.5])
    p_two = float(2.0 * min(np.mean(boot_d <= 0.0), np.mean(boot_d >= 0.0)))
    return {
        "n_prompts": n,
        "mean_a": round(float(a.mean()), 6),
        "mean_b": round(float(b.mean()), 6),
        "diff": round(float(d.mean()), 6),
        "ci_lo": round(float(lo), 6),
        "ci_hi": round(float(hi), 6),
        "boot_p_approx": round(min(1.0, p_two), 5),
    }


def summarize_subset(name: str, rows: list[dict], hist_label: str = "") -> dict:
    n = len(rows)
    if n == 0:
        return {}
    # Historical
    hist_known = [r for r in rows if r["hist_phys_ok"] in ("0", "1")]
    hist_ok = sum(1 for r in hist_known if r["hist_phys_ok"] == "1")
    hist_rate = hist_ok / len(hist_known) if hist_known else None

    conn_n = sum(1 for r in rows if r["connectivity_ok"] == "1")
    poff_n = sum(1 for r in rows if r["p_official_equiv_verdict"] == "STABLE")

    st_n = sum(1 for r in rows if r["p_frozen_verdict"] == "STABLE")
    un_n = sum(1 for r in rows if r["p_frozen_verdict"] == "UNSTABLE")
    ind_n = sum(1 for r in rows if r["p_frozen_verdict"] == "INDETERMINATE")
    ind_pre_n = sum(1 for r in rows if r["p_frozen_verdict"] == "INDETERMINATE" and r["precheck_status"] != "valid_geom")
    ind_sol_n = ind_n - ind_pre_n
    det_n = st_n + un_n

    # Semantic CLIP
    sem_rows = [r for r in rows if r["hist_sem_eval"] == "openclip_vitb32" and r["hist_sem_correct"] in ("0", "1")]
    sem_n = sum(1 for r in sem_rows if r["hist_sem_correct"] == "1")
    joint_n = sum(1 for r in sem_rows if r["hist_sem_correct"] == "1" and r["p_frozen_verdict"] == "STABLE")

    return {
        "dataset": name,
        "hist_evaluator": hist_label or rows[0]["hist_phys_evaluator"],
        "n_total": n,
        "hist_evaluated_n": len(hist_known),
        "hist_ok_n": hist_ok,
        "hist_rate": "" if hist_rate is None else f"{hist_rate:.4f}",
        "connectivity_ok_n": conn_n,
        "connectivity_rate": f"{conn_n / n:.4f}",
        "p_official_stable_n": poff_n,
        "p_official_rate": f"{poff_n / n:.4f}",
        "p_frozen_stable_n": st_n,
        "p_frozen_unstable_n": un_n,
        "p_frozen_indeterminate_n": ind_n,
        "p_frozen_indet_precheck_n": ind_pre_n,
        "p_frozen_indet_solver_n": ind_sol_n,
        "p_frozen_rate_overall": f"{st_n / n:.4f}",
        "p_frozen_rate_determinate": f"{st_n / det_n:.4f}" if det_n else "",
        "p_frozen_rate_optimistic": f"{(st_n + ind_n) / n:.4f}",
        "sem_clip_eval_n": len(sem_rows),
        "sem_clip_ok_n": sem_n if sem_rows else "",
        "sem_clip_rate": f"{sem_n / len(sem_rows):.4f}" if sem_rows else "",
        "joint_frozen_clip_n": joint_n if sem_rows else "",
        "joint_frozen_clip_rate": f"{joint_n / len(sem_rows):.4f}" if sem_rows else "",
    }


def main():
    with PER_OBS_TSV.open(encoding="utf-8") as f:
        obs = list(csv.DictReader(f, delimiter="\t"))
    with PER_STRUCT_TSV.open(encoding="utf-8") as f:
        structs = list(csv.DictReader(f, delimiter="\t"))

    unsolved = [r for r in obs if not r["p_frozen_verdict"]]
    if unsolved:
        raise RuntimeError(f"{len(unsolved)} observations lack P-frozen verdict! Run s2_reevaluate.py completely first.")

    by_exp = defaultdict(list)
    for r in obs:
        by_exp[r["source_exp"]].append(r)

    # ------------------------------------------------------------------
    # 1. Build historical_metric_comparison.tsv
    # ------------------------------------------------------------------
    comp_rows = []
    comp_rows.append(summarize_subset("A_BC002B_prefix", by_exp["BC002B_prefix"]))
    comp_rows.append(summarize_subset("A_BC002B_full", by_exp["BC002B_full"]))

    abl = by_exp["Ablation"]
    comp_rows.append(summarize_subset("B_Ablation_overall", abl))
    for ckpt in ("ep1", "ep5"):
        for cond in ("B0", "B50_nosup", "B50_sup"):
            sub = [r for r in abl if r["ckpt"] == ckpt and r["cond"] == cond]
            comp_rows.append(summarize_subset(f"B_Ablation_{ckpt}_{cond}", sub))

    comp_rows.append(summarize_subset("B_BC002_stop_nonempty", by_exp["BC002_stop"]))
    comp_rows.append(summarize_subset("C_BC003_prefix", by_exp["BC003_prefix"]))
    comp_rows.append(summarize_subset("C_BC003_full", by_exp["BC003_full"]))

    demo_r5 = [r for r in by_exp["SR001_demo"] if r["cond"] == "demo_r5"]
    comp_rows.append(summarize_subset("D_SR001_demo_r5", demo_r5))
    comp_rows.append(summarize_subset("D_SR001_demo_all13", by_exp["SR001_demo"]))
    comp_rows.append(summarize_subset("D_SR001_ref20", by_exp["SR001_ref20"]))
    comp_rows.append(summarize_subset("D_SR001_case1", by_exp["SR001_case1"]))

    m1 = by_exp["V3_M1"]
    comp_rows.append(summarize_subset("E_V3_M1_overall", m1))
    for ckpt in ("ep1", "ep5"):
        for cond in ("B0", "B1", "B10", "B50"):
            sub = [r for r in m1 if r["ckpt"] == ckpt and r["cond"] == cond]
            comp_rows.append(summarize_subset(f"E_V3_M1_{ckpt}_{cond}", sub))

    m2 = by_exp["V3_M2"]
    comp_rows.append(summarize_subset("E_V3_M2_overall", m2))
    for cond in ("B0", "B50"):
        sub = [r for r in m2 if r["cond"] == cond]
        comp_rows.append(summarize_subset(f"E_V3_M2_ep5_{cond}", sub))

    comp_rows.append(summarize_subset("E_V3_smoke_all29", by_exp["V3_smoke"]))
    comp_rows.append(summarize_subset("E_ref_brickgpt_90", by_exp["ref_brickgpt"]))
    comp_rows.append(summarize_subset("E_V2_e90_r32t_270", by_exp["V2_e90_r32t"]))

    comp_cols = list(comp_rows[0].keys())
    with (OUT / "historical_metric_comparison.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=comp_cols, delimiter="\t")
        w.writeheader()
        w.writerows(comp_rows)

    # ------------------------------------------------------------------
    # 2. Detailed Statistical Analysis for Q1 - Q6
    # ------------------------------------------------------------------
    def cell_prompt_means(rows_sub, metric_fn):
        by_p = defaultdict(list)
        for r in rows_sub:
            v = metric_fn(r)
            if v is not None:
                by_p[r["prompt_id"]].append(float(v))
        return {p: sum(vs) / len(vs) for p, vs in by_p.items()}

    m_pfrozen = lambda r: 1.0 if r["p_frozen_verdict"] == "STABLE" else 0.0
    m_pfrozen_det = lambda r: (1.0 if r["p_frozen_verdict"] == "STABLE" else 0.0) if r["p_frozen_verdict"] in ("STABLE", "UNSTABLE") else None
    m_conn = lambda r: 1.0 if r["connectivity_ok"] == "1" else 0.0
    m_hist = lambda r: 1.0 if r["hist_phys_ok"] == "1" else 0.0
    m_clip = lambda r: float(r["hist_sem_correct"]) if r["hist_sem_correct"] in ("0", "1") else None
    m_joint = lambda r: (1.0 if (r["p_frozen_verdict"] == "STABLE" and r["hist_sem_correct"] == "1") else 0.0) if r["hist_sem_correct"] in ("0", "1") else None

    # Q1, Q2, Q3 on Ablation (30 prompts)
    abl_cells = {}
    for ckpt in ("ep1", "ep5"):
        for cond in ("B0", "B50_nosup", "B50_sup"):
            sub = [r for r in abl if r["ckpt"] == ckpt and r["cond"] == cond]
            by_seed = {}
            for s in ("0", "1", "2"):
                ss = [r for r in sub if r["seed"] == s]
                by_seed[s] = {
                    "n": len(ss),
                    "p_frozen_stable": sum(1 for r in ss if r["p_frozen_verdict"] == "STABLE"),
                    "p_frozen_unstable": sum(1 for r in ss if r["p_frozen_verdict"] == "UNSTABLE"),
                    "p_frozen_indet": sum(1 for r in ss if r["p_frozen_verdict"] == "INDETERMINATE"),
                    "hist_ok": sum(1 for r in ss if r["hist_phys_ok"] == "1"),
                    "conn_ok": sum(1 for r in ss if r["connectivity_ok"] == "1"),
                    "clip_ok": sum(1 for r in ss if r["hist_sem_correct"] == "1"),
                    "joint_ok": sum(1 for r in ss if r["p_frozen_verdict"] == "STABLE" and r["hist_sem_correct"] == "1"),
                }
            m, lo, hi = prompt_clustered_boot_mean(list(cell_prompt_means(sub, m_pfrozen).values()))
            ms, los, his = prompt_clustered_boot_mean(list(cell_prompt_means(sub, m_clip).values()))
            mj, loj, hij = prompt_clustered_boot_mean(list(cell_prompt_means(sub, m_joint).values()))
            abl_cells[f"{ckpt}_{cond}"] = {
                "p_frozen": {"mean": round(m, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4)},
                "clip": {"mean": round(ms, 4), "ci_lo": round(los, 4), "ci_hi": round(his, 4)},
                "joint": {"mean": round(mj, 4), "ci_lo": round(loj, 4), "ci_hi": round(hij, 4)},
                "by_seed": by_seed,
            }

    # Check how B50_nosup floating-labeled items behave under P-frozen vs connectivity!
    nosup_rows = [r for r in abl if r["cond"] == "B50_nosup"]
    nosup_valid_geom = [r for r in nosup_rows if r["precheck_status"] == "valid_geom"]
    nosup_floating_hist = [r for r in nosup_valid_geom if r["hist_phys_failure"] == "floating"]
    nosup_floating_pfrozen_stable = [r for r in nosup_floating_hist if r["p_frozen_verdict"] == "STABLE"]
    nosup_floating_pfrozen_unstable = [r for r in nosup_floating_hist if r["p_frozen_verdict"] == "UNSTABLE"]

    q1_r2 = {
        "ep1_sup_vs_nosup_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_nosup"], m_pfrozen),
        ),
        "ep1_sup_vs_nosup_hist": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_hist),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_nosup"], m_hist),
        ),
        "ep1_sup_vs_nosup_clip": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_clip),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_nosup"], m_clip),
        ),
        "ep1_sup_vs_nosup_joint": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_joint),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_nosup"], m_joint),
        ),
        "ep5_sup_vs_nosup_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_nosup"], m_pfrozen),
        ),
        "ep5_sup_vs_nosup_hist": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_hist),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_nosup"], m_hist),
        ),
        "ep5_sup_vs_nosup_clip": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_clip),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_nosup"], m_clip),
        ),
        "ep5_sup_vs_nosup_joint": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_joint),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_nosup"], m_joint),
        ),
        "pooled_sup_vs_nosup_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["cond"] == "B50_sup"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["cond"] == "B50_nosup"], m_pfrozen),
        ),
        "nosup_floating_audit": {
            "total_nosup": len(nosup_rows),
            "valid_geom_nosup": len(nosup_valid_geom),
            "hist_floating_among_valid_geom": len(nosup_floating_hist),
            "hist_floating_but_p_frozen_STABLE": len(nosup_floating_pfrozen_stable),
            "hist_floating_and_p_frozen_UNSTABLE": len(nosup_floating_pfrozen_unstable),
            "examples_floating_but_p_frozen_STABLE": [r["raw_key"] for r in nosup_floating_pfrozen_stable[:10]],
        },
        "r2_interaction_ep1_vs_ep5_pfrozen": prompt_clustered_boot_diff(
            {
                p: cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_pfrozen)[p]
                   - cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_nosup"], m_pfrozen)[p]
                for p in set(r["prompt_id"] for r in abl)
            },
            {
                p: cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_pfrozen)[p]
                   - cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_nosup"], m_pfrozen)[p]
                for p in set(r["prompt_id"] for r in abl)
            },
        ),
    }

    # Q2 & Q3 on V3_M1 (90 prompts) and V3_M2 (42 prompts)
    m1_cells = {}
    for ckpt in ("ep1", "ep5"):
        for cond in ("B0", "B1", "B10", "B50"):
            sub = [r for r in m1 if r["ckpt"] == ckpt and r["cond"] == cond]
            m, lo, hi = prompt_clustered_boot_mean(list(cell_prompt_means(sub, m_pfrozen).values()))
            ms, los, his = prompt_clustered_boot_mean(list(cell_prompt_means(sub, m_clip).values()))
            mj, loj, hij = prompt_clustered_boot_mean(list(cell_prompt_means(sub, m_joint).values()))
            det_sub = [r for r in sub if r["p_frozen_verdict"] in ("STABLE", "UNSTABLE")]
            m1_cells[f"{ckpt}_{cond}"] = {
                "n_total": len(sub),
                "n_determinate": len(det_sub),
                "n_stable": sum(1 for r in sub if r["p_frozen_verdict"] == "STABLE"),
                "n_unstable": sum(1 for r in sub if r["p_frozen_verdict"] == "UNSTABLE"),
                "n_indet_precheck": sum(1 for r in sub if r["p_frozen_verdict"] == "INDETERMINATE" and r["precheck_status"] != "valid_geom"),
                "n_indet_solver": sum(1 for r in sub if r["p_frozen_verdict"] == "INDETERMINATE" and r["precheck_status"] == "valid_geom"),
                "p_frozen": {"mean": round(m, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4)},
                "p_frozen_determinate_rate": round(sum(1 for r in det_sub if r["p_frozen_verdict"] == "STABLE") / len(det_sub), 4) if det_sub else None,
                "clip": {"mean": round(ms, 4), "ci_lo": round(los, 4), "ci_hi": round(his, 4)},
                "joint": {"mean": round(mj, 4), "ci_lo": round(loj, 4), "ci_hi": round(hij, 4)},
            }

    q2_budget = {
        "abl_ep1_B50sup_vs_B0_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B0"], m_pfrozen),
        ),
        "abl_ep5_B50sup_vs_B0_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B0"], m_pfrozen),
        ),
        "m1_ep1_B50_vs_B0_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B50"], m_pfrozen),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B0"], m_pfrozen),
        ),
        "m1_ep5_B50_vs_B0_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B50"], m_pfrozen),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B0"], m_pfrozen),
        ),
        "m1_ep1_B50_vs_B0_joint": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B50"], m_joint),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B0"], m_joint),
        ),
        "m1_ep5_B50_vs_B0_joint": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B50"], m_joint),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B0"], m_joint),
        ),
        "m2_ep5_B50_vs_B0_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m2 if r["cond"] == "B50"], m_pfrozen),
            cell_prompt_means([r for r in m2 if r["cond"] == "B0"], m_pfrozen),
        ),
        "m2_ep5_B50_vs_B0_joint": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m2 if r["cond"] == "B50"], m_joint),
            cell_prompt_means([r for r in m2 if r["cond"] == "B0"], m_joint),
        ),
    }

    q3_ckpt = {
        "abl_B0_ep5_vs_ep1_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B0"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B0"], m_pfrozen),
        ),
        "abl_B50nosup_ep5_vs_ep1_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_nosup"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_nosup"], m_pfrozen),
        ),
        "abl_B50sup_ep5_vs_ep1_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_pfrozen),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_pfrozen),
        ),
        "abl_B50sup_ep5_vs_ep1_clip": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep5" and r["cond"] == "B50_sup"], m_clip),
            cell_prompt_means([r for r in abl if r["ckpt"] == "ep1" and r["cond"] == "B50_sup"], m_clip),
        ),
        "m1_B0_ep5_vs_ep1_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B0"], m_pfrozen),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B0"], m_pfrozen),
        ),
        "m1_B50_ep5_vs_ep1_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B50"], m_pfrozen),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B50"], m_pfrozen),
        ),
        "m1_B50_ep5_vs_ep1_clip": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B50"], m_clip),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B50"], m_clip),
        ),
        "m1_B50_ep5_vs_ep1_joint": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B50"], m_joint),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B50"], m_joint),
        ),
        "m1_B0_ep5_vs_ep1_clip": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B0"], m_clip),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B0"], m_clip),
        ),
        "m1_B0_ep5_vs_ep1_joint": prompt_clustered_boot_diff(
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep5" and r["cond"] == "B0"], m_joint),
            cell_prompt_means([r for r in m1 if r["ckpt"] == "ep1" and r["cond"] == "B0"], m_joint),
        ),
    }

    # ------------------------------------------------------------------
    # 3. Q4: BC-002B Prefix vs Full (175 paired) + BC-002_stop + BC-003 (P01..P09)
    # ------------------------------------------------------------------
    pre_by_pk = {r["pair_key"]: r for r in by_exp["BC002B_prefix"]}
    ful_by_pk = {r["pair_key"]: r for r in by_exp["BC002B_full"]}
    stp_by_pk = {r["pair_key"]: r for r in by_exp["BC002_stop"]}
    pks = sorted(pre_by_pk.keys())
    assert len(pks) == 175

    trans_phys = Counter((pre_by_pk[k]["p_frozen_verdict"], ful_by_pk[k]["p_frozen_verdict"]) for k in pks)
    trans_clip = Counter((pre_by_pk[k]["hist_sem_correct"], ful_by_pk[k]["hist_sem_correct"]) for k in pks)
    trans_joint = Counter((
        int(pre_by_pk[k]["p_frozen_verdict"] == "STABLE" and pre_by_pk[k]["hist_sem_correct"] == "1"),
        int(ful_by_pk[k]["p_frozen_verdict"] == "STABLE" and ful_by_pk[k]["hist_sem_correct"] == "1"),
    ) for k in pks)

    # Breakdown by cond (B50_sup vs B50_nosup) in BC-002B
    bc2b_by_cond = {}
    for cond_val in ("B50_sup", "B50_nosup"):
        sub_pks = [k for k in pks if pre_by_pk[k]["cond"] == cond_val]
        bc2b_by_cond[cond_val] = {
            "n": len(sub_pks),
            "prefix_hist_ok": sum(1 for k in sub_pks if pre_by_pk[k]["hist_phys_ok"] == "1"),
            "prefix_pfrozen_stable": sum(1 for k in sub_pks if pre_by_pk[k]["p_frozen_verdict"] == "STABLE"),
            "prefix_pfrozen_unstable": sum(1 for k in sub_pks if pre_by_pk[k]["p_frozen_verdict"] == "UNSTABLE"),
            "prefix_clip_ok": sum(1 for k in sub_pks if pre_by_pk[k]["hist_sem_correct"] == "1"),
            "prefix_joint": sum(1 for k in sub_pks if pre_by_pk[k]["p_frozen_verdict"] == "STABLE" and pre_by_pk[k]["hist_sem_correct"] == "1"),
            "full_hist_ok": sum(1 for k in sub_pks if ful_by_pk[k]["hist_phys_ok"] == "1"),
            "full_pfrozen_stable": sum(1 for k in sub_pks if ful_by_pk[k]["p_frozen_verdict"] == "STABLE"),
            "full_pfrozen_unstable": sum(1 for k in sub_pks if ful_by_pk[k]["p_frozen_verdict"] == "UNSTABLE"),
            "full_pfrozen_indet": sum(1 for k in sub_pks if ful_by_pk[k]["p_frozen_verdict"] == "INDETERMINATE"),
            "full_clip_ok": sum(1 for k in sub_pks if ful_by_pk[k]["hist_sem_correct"] == "1"),
            "full_joint": sum(1 for k in sub_pks if ful_by_pk[k]["p_frozen_verdict"] == "STABLE" and ful_by_pk[k]["hist_sem_correct"] == "1"),
            "stop_hist_ok": sum(1 for k in sub_pks if stp_by_pk[k]["hist_phys_ok"] == "1"),
            "stop_pfrozen_stable": sum(1 for k in sub_pks if stp_by_pk[k]["p_frozen_verdict"] == "STABLE"),
            "stop_pfrozen_unstable": sum(1 for k in sub_pks if stp_by_pk[k]["p_frozen_verdict"] == "UNSTABLE"),
        }

    # Joint 4-quadrant breakdown for BC-002B and V3_M1
    def quad_counts(rows_sub):
        c = Counter()
        for r in rows_sub:
            if r["hist_sem_correct"] not in ("0", "1"):
                continue
            pv = r["p_frozen_verdict"]
            sv = "CLIP_OK" if r["hist_sem_correct"] == "1" else "CLIP_FAIL"
            c[f"{pv}|{sv}"] += 1
        return dict(c)

    # Prompt-clustered CIs for BC-002B full - prefix
    q4_bc2b = {
        "n_pairs": len(pks),
        "prefix_pfrozen_counts": dict(Counter(pre_by_pk[k]["p_frozen_verdict"] for k in pks)),
        "full_pfrozen_counts": dict(Counter(ful_by_pk[k]["p_frozen_verdict"] for k in pks)),
        "stop_pfrozen_counts": dict(Counter(stp_by_pk[k]["p_frozen_verdict"] for k in pks)),
        "prefix_vs_full_phys_transitions": {f"{a}->{b}": v for (a, b), v in trans_phys.items()},
        "prefix_vs_full_clip_transitions": {f"{a}->{b}": v for (a, b), v in trans_clip.items()},
        "prefix_vs_full_joint_transitions": {f"{a}->{b}": v for (a, b), v in trans_joint.items()},
        "full_minus_prefix_pfrozen": prompt_clustered_boot_diff(
            cell_prompt_means(list(ful_by_pk.values()), m_pfrozen),
            cell_prompt_means(list(pre_by_pk.values()), m_pfrozen),
        ),
        "full_minus_prefix_clip": prompt_clustered_boot_diff(
            cell_prompt_means(list(ful_by_pk.values()), m_clip),
            cell_prompt_means(list(pre_by_pk.values()), m_clip),
        ),
        "full_minus_prefix_joint": prompt_clustered_boot_diff(
            cell_prompt_means(list(ful_by_pk.values()), m_joint),
            cell_prompt_means(list(pre_by_pk.values()), m_joint),
        ),
        "by_cond": bc2b_by_cond,
        "quadrants_bc002b_prefix": quad_counts(list(pre_by_pk.values())),
        "quadrants_bc002b_full": quad_counts(list(ful_by_pk.values())),
        "bc003_summary": {
            "total_pairs": 20,
            "decoded_P01_P09_prefix_pfrozen": dict(Counter(r["p_frozen_verdict"] for r in by_exp["BC003_prefix"] if r["bc003_decoded_flag"] == "1")),
            "decoded_P01_P09_full_pfrozen": dict(Counter(r["p_frozen_verdict"] for r in by_exp["BC003_full"] if r["bc003_decoded_flag"] == "1")),
            "blind_P10_P20_prefix_pfrozen": dict(Counter(r["p_frozen_verdict"] for r in by_exp["BC003_prefix"] if r["bc003_decoded_flag"] == "0")),
            "blind_P10_P20_full_pfrozen": dict(Counter(r["p_frozen_verdict"] for r in by_exp["BC003_full"] if r["bc003_decoded_flag"] == "0")),
        },
    }

    # ------------------------------------------------------------------
    # 4. Q5: SR-001 item-by-item P-official vs P-frozen reconciliation
    # ------------------------------------------------------------------
    sr_items = []
    for r in by_exp["SR001_demo"] + by_exp["SR001_ref20"] + by_exp["SR001_case1"]:
        sr_items.append({
            "source_exp": r["source_exp"],
            "raw_key": r["raw_key"],
            "label": r["label"],
            "n_bricks": int(r["n_bricks_raw"]),
            "connectivity_ok": r["connectivity_ok"],
            "n_bricks_no_support_below": r["n_bricks_no_support_below"],
            "hist_phys_ok": r["hist_phys_ok"],
            "hist_official_score": r["hist_official_score"],
            "p_official_equiv": r["p_official_equiv_verdict"],
            "official_direct_verdict": r["official_direct_verdict"],
            "official_direct_max_score": r["official_direct_max_score"],
            "p_frozen_verdict": r["p_frozen_verdict"],
            "p_frozen_max_score": r["max_score"],
            "max_abs_residual": r["max_abs_residual"],
            "flipped_official_vs_frozen": (
                r["p_official_equiv_verdict"] != r["p_frozen_verdict"]
                or (r["official_direct_verdict"] and r["official_direct_verdict"] != r["p_frozen_verdict"])
            ),
        })

    # Also check ALL boundary disagreements across ALL 1,669 valid observations!
    disagree_structs = [
        s for s in structs
        if s["precheck_status"] == "valid_geom" and s["p_official_equiv_verdict"] != s["p_frozen_verdict"]
    ]
    solver_nonopt_structs = [
        s for s in structs
        if s["precheck_status"] == "valid_geom" and s["solver_status"] not in ("2", "")
    ]

    # ------------------------------------------------------------------
    # 5. Build Bad-Case Atlas across quadrants using EXISTING frozen PNGs
    # ------------------------------------------------------------------
    atlas_rows = []
    # Pick representative cases with verified existing PNGs from BC-002B, V3_M1, SR-001_demo:
    # Quadrant Q1: STABLE & CLIP_FAIL (physically valid, semantic mismatch / partial)
    # Quadrant Q2: STABLE & CLIP_OK (joint success)
    # Quadrant Q3: UNSTABLE & CLIP_OK (looks plausible / CLIP hits, fails physics)
    # Quadrant Q4: INDETERMINATE(precheck) & CLIP_OK (bypassed check looks semantic via fallback!)
    # Quadrant Q5: P-official vs P-frozen flips OR floating-in-R2 but P-frozen STABLE!
    def pick_first(lst, n=4):
        seen_p = set()
        out = []
        for r in lst:
            if not r["render_path"]:
                continue
            if r["prompt_id"] in seen_p:
                continue
            seen_p.add(r["prompt_id"])
            out.append(r)
            if len(out) >= n:
                break
        return out

    q_groups = [
        ("STABLE_CLIP_OK_M1", [r for r in m1 if r["p_frozen_verdict"] == "STABLE" and r["hist_sem_correct"] == "1" and r["cond"] == "B50"]),
        ("STABLE_CLIP_FAIL_M1", [r for r in m1 if r["p_frozen_verdict"] == "STABLE" and r["hist_sem_correct"] == "0" and r["cond"] == "B50"]),
        ("UNSTABLE_CLIP_OK_BC002B_prefix", [r for r in by_exp["BC002B_prefix"] if r["p_frozen_verdict"] == "UNSTABLE" and r["hist_sem_correct"] == "1"]),
        ("INDET_COLLISION_CLIP_OK_BC002B_full", [r for r in by_exp["BC002B_full"] if r["p_frozen_verdict"] == "INDETERMINATE" and r["hist_sem_correct"] == "1"]),
        ("FLOATING_HIST_BUT_PFROZEN_STABLE", [r for r in by_exp["BC002B_prefix"] if r["hist_phys_failure"] == "floating" and r["p_frozen_verdict"] == "STABLE"]),
        ("UNSTABLE_M1_B0", [r for r in m1 if r["p_frozen_verdict"] == "UNSTABLE" and r["cond"] == "B0"]),
    ]
    idx_c = 0
    for qname, cand_list in q_groups:
        for r in pick_first(cand_list, n=4):
            idx_c += 1
            src_png = ROOT / r["render_path"]
            dst_name = f"C{idx_c:02d}_{qname}__{r['struct_id']}.png"
            dst_png = ATLAS / dst_name
            if src_png.exists():
                shutil.copy2(src_png, dst_png)
            atlas_rows.append({
                "atlas_id": f"C{idx_c:02d}",
                "category_bucket": qname,
                "obs_id": r["obs_id"],
                "source_exp": r["source_exp"],
                "ckpt": r["ckpt"],
                "cond": r["cond"],
                "prompt_id": r["prompt_id"],
                "label": r["label"],
                "caption": r["caption"],
                "n_bricks": r["n_bricks_raw"],
                "precheck_status": r["precheck_status"],
                "connectivity_ok": r["connectivity_ok"],
                "hist_phys_ok": r["hist_phys_ok"],
                "hist_phys_failure": r["hist_phys_failure"],
                "p_frozen_verdict": r["p_frozen_verdict"],
                "p_frozen_reason": r["p_frozen_reason"],
                "p_official_equiv": r["p_official_equiv_verdict"],
                "hist_sem_top1": r["hist_sem_top1"],
                "hist_sem_correct": r["hist_sem_correct"],
                "atlas_png": dst_name,
                "source_png": r["render_path"],
            })

    # Also copy SR-001 flipped / demo representative PNGs
    for r in by_exp["SR001_demo"]:
        if r["cond"] == "demo_r5" and r["render_path"]:
            if r["p_official_equiv_verdict"] != r["p_frozen_verdict"] or r["raw_key"] in ("demo_P02", "demo_P09", "demo_ex_chair-2"):
                idx_c += 1
                src_png = ROOT / r["render_path"]
                dst_name = f"C{idx_c:02d}_SR001_{r['raw_key']}.png"
                if src_png.exists():
                    shutil.copy2(src_png, ATLAS / dst_name)
                atlas_rows.append({
                    "atlas_id": f"C{idx_c:02d}",
                    "category_bucket": "SR001_demo_reconciliation",
                    "obs_id": r["obs_id"],
                    "source_exp": r["source_exp"],
                    "ckpt": r["ckpt"],
                    "cond": r["cond"],
                    "prompt_id": r["prompt_id"],
                    "label": r["label"],
                    "caption": r["caption"],
                    "n_bricks": r["n_bricks_raw"],
                    "precheck_status": r["precheck_status"],
                    "connectivity_ok": r["connectivity_ok"],
                    "hist_phys_ok": r["hist_phys_ok"],
                    "hist_phys_failure": r["hist_phys_failure"],
                    "p_frozen_verdict": r["p_frozen_verdict"],
                    "p_frozen_reason": r["p_frozen_reason"],
                    "p_official_equiv": r["p_official_equiv_verdict"],
                    "hist_sem_top1": r["hist_sem_top1"],
                    "hist_sem_correct": r["hist_sem_correct"],
                    "atlas_png": dst_name,
                    "source_png": r["render_path"],
                })

    if atlas_rows:
        with (ATLAS / "atlas_cases.tsv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(atlas_rows[0].keys()), delimiter="\t")
            w.writeheader()
            w.writerows(atlas_rows)

    summary = {
        "ablation_cells": abl_cells,
        "q1_r2": q1_r2,
        "m1_cells": m1_cells,
        "m2_cells": {
            cond: summarize_subset(f"M2_{cond}", [r for r in m2 if r["cond"] == cond])
            for cond in ("B0", "B50")
        },
        "q2_budget": q2_budget,
        "q3_ckpt": q3_ckpt,
        "q4_bc002b": q4_bc2b,
        "q5_sr001": {
            "demo_r5_summary": summarize_subset("SR001_demo_r5", demo_r5),
            "demo_all13_summary": summarize_subset("SR001_demo_all13", by_exp["SR001_demo"]),
            "ref20_summary": summarize_subset("SR001_ref20", by_exp["SR001_ref20"]),
            "case1_summary": summarize_subset("SR001_case1", by_exp["SR001_case1"]),
            "items": sr_items,
            "flipped_items": [it for it in sr_items if it["flipped_official_vs_frozen"]],
        },
        "quadrants_m1_all": quad_counts(m1),
        "quadrants_m1_by_cell": {
            f"{ckpt}_{cond}": quad_counts([r for r in m1 if r["ckpt"] == ckpt and r["cond"] == cond])
            for ckpt in ("ep1", "ep5") for cond in ("B0", "B1", "B10", "B50")
        },
        "official_vs_frozen_disagreements_total": len(disagree_structs),
        "official_vs_frozen_disagreement_examples": disagree_structs[:30],
        "solver_non_optimal_structs_total": len(solver_nonopt_structs),
        "solver_non_optimal_structs": solver_nonopt_structs,
        "atlas_count": len(atlas_rows),
    }
    (OUT / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Reconciliation done! Official-vs-frozen boundary disagreements across all unique structs: {len(disagree_structs)}, non-OPTIMAL solver structs: {len(solver_nonopt_structs)}")
    print(f"SR-001 flips: {len(summary['q5_sr001']['flipped_items'])}, Atlas cases: {len(atlas_rows)}")


if __name__ == "__main__":
    main()
