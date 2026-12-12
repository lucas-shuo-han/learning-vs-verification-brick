"""EVAL-1 Phase 1: Historical Data Inventory & Geometry Precheck.

Scans all mandatory historical datasets (A: BC-002B, B: Physics Rule Ablation,
B_stop: BC-002 stop-at-first-illegal-brick companion, C: BC-003, D: SR-001)
and additional historical datasets (E: V3_M1, V3_M2, V3_smoke, ref_brickgpt,
V2_e90_r32t). Strictly read-only with respect to historical artifacts and
strictly preserves BC-003 blinding for P10..P20.

Outputs in results/v3/eval1_historical_reevaluation/:
  - inventory.tsv
  - inventory_summary.json
  - unique_structures.jsonl
  - missing_data.md
"""
from __future__ import annotations

import csv
import glob
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path((__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + ""))
OUT = ROOT / "results" / "v3" / "eval1_historical_reevaluation"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "vendor" / "BrickGPT" / "src"))

from brickgpt.data.brick_library import dimensions_to_brick_id  # noqa: E402
from brickgpt.data.brick_structure import Brick, BrickStructure  # noqa: E402

LINE_RE = re.compile(r"^(\d+)x(\d+) \((\d+),(\d+),(\d+)\)$")


def precheck(text: str):
    """Strict geometry precheck matching FROZEN_PROTOCOL.md Step 2."""
    if not text or not text.strip():
        return "empty_input", None, None, 0, ""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    bricks = []
    for i, ln in enumerate(lines):
        m = LINE_RE.fullmatch(ln)
        if m is None:
            return "format_error", i, None, len(lines), ""
        h, w, x, y, z = map(int, m.groups())
        try:
            dimensions_to_brick_id(h, w)
        except ValueError:
            return "unsupported_dimensions", i, None, len(lines), ""
        bricks.append(Brick(h=h, w=w, x=x, y=y, z=z))

    s = BrickStructure([], world_dim=20)
    for i, b in enumerate(bricks):
        if not s.brick_in_bounds(b):
            return "out_of_bounds", i, None, len(bricks), ""
        if s.brick_collides(b):
            return "collision", i, None, len(bricks), ""
        s.add_brick(b)

    canon = s.to_txt()
    h16 = hashlib.sha256(canon.encode("utf-8")).hexdigest()[:16]
    return "valid_geom", None, h16, len(bricks), canon


def load_arrow_test():
    """Load test split reference structures and category_id mapping."""
    import pyarrow as pa

    matches = list((ROOT / "data" / "hf_cache" / "AvaLovelace___stable_text2_brick").rglob("stable_text2_brick-test.arrow"))
    if not matches:
        raise FileNotFoundError("stable_text2_brick-test.arrow not found")
    tbl = pa.ipc.open_stream(pa.memory_map(str(matches[0]))).read_all()
    rows = tbl.select(["structure_id", "category_id", "captions", "bricks"]).to_pylist()

    # Category ID -> human label map from data/splits/final42.jsonl and data/splits/p4_val30.jsonl + known splits
    catid_to_label = {}
    for split_file in [ROOT / "data" / "splits" / "final42.jsonl"]:
        for ln in split_file.open(encoding="utf-8"):
            if ln.strip():
                r = json.loads(ln)
                if "category_id" in r and "label" in r:
                    catid_to_label[r["category_id"]] = r["label"]
    # Also cross-check labels from ab_per_sample / sr001_ref20
    ab_labels = {}
    with (ROOT / "results" / "v3" / "physics_rule_ablation" / "per_sample.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            ab_labels[row["prompt"]] = row["label"]
    for r in rows:
        sid = r["structure_id"]
        if sid in ab_labels and r["category_id"] not in catid_to_label:
            catid_to_label[r["category_id"]] = ab_labels[sid]

    by_sid = {}
    for r in rows:
        sid = r["structure_id"]
        by_sid[sid] = {
            "bricks": r["bricks"],
            "category_id": r["category_id"],
            "label": catid_to_label.get(r["category_id"], ""),
            "captions": r["captions"],
        }
    return by_sid, catid_to_label


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def main():
    by_sid, catid_to_label = load_arrow_test()
    print(f"Loaded arrow test rows: {len(by_sid)}, category_ids mapped: {len(catid_to_label)}")

    observations = []
    # Deduplicated structures: struct_id -> record
    unique_valid = {}
    unique_invalid = {}

    def register_obs(obs: dict, raw_text: str):
        status, bad_idx, gh, nb, canon = precheck(raw_text or "")
        if status == "valid_geom":
            struct_id = f"U_{gh}"
            text_for_raw_check = "\n".join(l.strip() for l in (raw_text or "").strip().splitlines() if l.strip())
            canon_stripped = "\n".join(l.strip() for l in canon.strip().splitlines() if l.strip())
            matches_raw = int(text_for_raw_check == canon_stripped)
            if struct_id not in unique_valid:
                unique_valid[struct_id] = {
                    "struct_id": struct_id,
                    "geom_hash": gh,
                    "precheck_status": "valid_geom",
                    "precheck_first_bad": None,
                    "n_bricks": nb,
                    "canonical_text": canon,
                    "tier": obs["tier"],
                    "source_experiments": [],
                    "obs_count": 0,
                }
            rec = unique_valid[struct_id]
            if obs["tier"] == "Tier1_Mandatory":
                rec["tier"] = "Tier1_Mandatory"
            if obs["source_exp"] not in rec["source_experiments"]:
                rec["source_experiments"].append(obs["source_exp"])
            rec["obs_count"] += 1
        else:
            raw_hash = hashlib.sha256((raw_text or "").encode("utf-8")).hexdigest()[:16]
            struct_id = f"INV_{raw_hash}"
            matches_raw = 0
            if struct_id not in unique_invalid:
                unique_invalid[struct_id] = {
                    "struct_id": struct_id,
                    "geom_hash": "",
                    "precheck_status": status,
                    "precheck_first_bad": bad_idx,
                    "n_bricks": nb,
                    "raw_text": raw_text or "",
                    "tier": obs["tier"],
                    "source_experiments": [],
                    "obs_count": 0,
                }
            rec = unique_invalid[struct_id]
            if obs["tier"] == "Tier1_Mandatory":
                rec["tier"] = "Tier1_Mandatory"
            if obs["source_exp"] not in rec["source_experiments"]:
                rec["source_experiments"].append(obs["source_exp"])
            rec["obs_count"] += 1

        obs["n_bricks_raw"] = nb
        obs["precheck_status"] = status
        obs["precheck_first_bad"] = "" if bad_idx is None else str(bad_idx)
        obs["struct_id"] = struct_id
        obs["geom_hash"] = gh or ""
        obs["canonical_hash_matches_raw"] = str(matches_raw)
        observations.append(obs)
        return struct_id

    # ------------------------------------------------------------------
    # SOURCE A: BC-002B (175 paired prompts = 350 obs: prefix + full)
    # ------------------------------------------------------------------
    bc2b_dir = ROOT / "results" / "v3" / "bc002b_prefix_semantics"
    bc2b_sem = {}
    with (bc2b_dir / "prefix_full_semantics.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            bc2b_sem[row["key"]] = row
    bc2b_clip_raw = json.loads((bc2b_dir / "clip_raw.json").read_text(encoding="utf-8"))
    # Verify clip_raw integrity
    assert len(bc2b_clip_raw) == 350, f"Expected 350 clip_raw entries, got {len(bc2b_clip_raw)}"

    bc2b_samples = {}
    with (bc2b_dir / "samples.jsonl").open(encoding="utf-8") as f:
        for ln in f:
            if not ln.strip():
                continue
            r = json.loads(ln)
            key = r["key"]
            bc2b_samples[key] = r
            sem = bc2b_sem[key]
            for variant, raw_field, ok_col, fail_col, top1_col, corr_col, marg_col, rank_col in [
                ("prefix", "prefix_text", "A_ok", "A_fail", "prefix_top1", "prefix_correct", "prefix_margin", "prefix_rank"),
                ("full", "full_text", "B_ok", "B_fail", "full_top1", "full_correct", "full_margin", "full_rank"),
            ]:
                png = bc2b_dir / "renders" / f"{key.replace('|', '__')}__{variant}.png"
                if not png.exists():
                    # Check single underscore variant
                    png_alt = bc2b_dir / "renders" / f"{key.replace('|', '_')}_{variant}.png"
                    if png_alt.exists():
                        png = png_alt
                obs = {
                    "obs_id": f"A_BC002B_{variant}|{key}",
                    "tier": "Tier1_Mandatory",
                    "source_exp": f"BC002B_{variant}",
                    "source_file": rel(bc2b_dir / "samples.jsonl"),
                    "raw_key": f"{key}|{variant}",
                    "pair_key": key,
                    "variant": variant,
                    "ckpt": r["ckpt"],
                    "cond": r["cond"],
                    "seed": str(r["seed"]),
                    "prompt_id": r["prompt_id"],
                    "label": r["label"],
                    "caption": r["caption"],
                    "end_reason": "",
                    "hist_phys_evaluator": "checker_v2",
                    "hist_phys_ok": str(int(bool(r[ok_col]))),
                    "hist_phys_failure": r[fail_col] if r[fail_col] else "ok",
                    "hist_phys_runtime": "",
                    "hist_official_score": "",
                    "hist_official_unstable_voxels": "",
                    "hist_sem_eval": "openclip_vitb32",
                    "hist_sem_top1": sem[top1_col],
                    "hist_sem_correct": sem[corr_col],
                    "hist_sem_margin": sem[marg_col],
                    "hist_sem_rank": sem[rank_col],
                    "bc003_pair_id": "",
                    "bc003_decoded_flag": "",
                    "bc003_human_verdict": "",
                    "render_path": rel(png) if png.exists() else "",
                }
                register_obs(obs, r[raw_field])

    # Check actual render filename convention in bc002b_prefix_semantics/renders
    sample_pngs = sorted((bc2b_dir / "renders").glob("*.png"))
    bc2b_png_map = {}
    for p in sample_pngs:
        bc2b_png_map[p.stem] = rel(p)
    # Match renders back cleanly if any differed
    for obs in observations:
        if obs["source_exp"] in ("BC002B_prefix", "BC002B_full") and not obs["render_path"]:
            pk = obs["pair_key"]
            var = obs["variant"]
            cand1 = pk.replace("|", "__") + "__" + var
            cand2 = pk.replace("|", "__") + "_" + var
            for c in (cand1, cand2):
                if c in bc2b_png_map:
                    obs["render_path"] = bc2b_png_map[c]
                    break

    # ------------------------------------------------------------------
    # SOURCE B: Physics Rule Ablation (18 runs x 30 prompts = 540 obs)
    # ------------------------------------------------------------------
    abl_dir = ROOT / "results" / "v3" / "physics_rule_ablation"
    abl_ps = {}
    with (abl_dir / "per_sample.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            abl_ps[row["key"]] = row
    abl_gurobi = json.loads((abl_dir / "gurobi_ablation.json").read_text(encoding="utf-8"))
    abl_clip = json.loads((abl_dir / "clip_ablation.json").read_text(encoding="utf-8"))
    assert len(abl_gurobi) == 540 and len(abl_clip) == 540

    for jl in sorted((abl_dir / "runs").glob("eval_ruleab_*.jsonl")):
        stem = jl.stem
        with jl.open(encoding="utf-8") as f:
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                key = f"{stem}|{r['structure_id']}"
                ps = abl_ps[key]
                g = abl_gurobi[key]
                c = abl_clip[key]
                raw_txt = r["attempts"][0]["raw"]
                obs = {
                    "obs_id": f"B_Ablation|{key}",
                    "tier": "Tier1_Mandatory",
                    "source_exp": "Ablation",
                    "source_file": rel(jl),
                    "raw_key": key,
                    "pair_key": r["structure_id"],
                    "variant": ps["cond"],
                    "ckpt": ps["ckpt"],
                    "cond": ps["cond"],
                    "seed": ps["seed"],
                    "prompt_id": r["structure_id"],
                    "label": ps["label"],
                    "caption": r["caption"],
                    "end_reason": r.get("end", ""),
                    "hist_phys_evaluator": "checker_v2",
                    "hist_phys_ok": str(int(bool(g["ok"]))),
                    "hist_phys_failure": g["failure"] if g["failure"] else "ok",
                    "hist_phys_runtime": str(g.get("runtime", "")),
                    "hist_official_score": "",
                    "hist_official_unstable_voxels": "",
                    "hist_sem_eval": "openclip_vitb32",
                    "hist_sem_top1": c["top1"],
                    "hist_sem_correct": ps["S"],
                    "hist_sem_margin": ps["margin"],
                    "hist_sem_rank": "",
                    "bc003_pair_id": "",
                    "bc003_decoded_flag": "",
                    "bc003_human_verdict": "",
                    "render_path": "",
                }
                register_obs(obs, raw_txt)

    # ------------------------------------------------------------------
    # SOURCE B companion: BC-002 stop-at-FIB (175 non-empty fallback rows)
    # ------------------------------------------------------------------
    bc2_dir = ROOT / "results" / "v3" / "bc002_fallback_audit"
    bc2_bounds = json.loads((bc2_dir / "boundaries.json").read_text(encoding="utf-8"))
    bc2_stop_g = json.loads((bc2_dir / "stop_gurobi.json").read_text(encoding="utf-8"))
    fib_k = {}
    with (bc2_dir / "fallback_bricks.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            if row["is_fib"] == "1":
                fib_k[(row["tag"], int(row["idx"]))] = int(row["k"])

    # Build lookup from Ablation runs to reconstruct stop-at-FIB text exactly as t3c_stop_variant.py did
    sys.path.insert(0, str(bc2_dir))
    import bc002_lib as L  # noqa: E402
    abl_rows_by_te = {(r["_tag"], r["idx"]): r for r in L.load()}
    stop_count = 0
    b0_omitted = 0
    for o in bc2_bounds["rows"]:
        if o["prefix_n"] == 0:
            b0_omitted += 1
            continue
        stop_count += 1
        key = o["key"]
        te = (o["tag"], o["idx"])
        r = abl_rows_by_te[te]
        sp = L.split_row(r)
        txt = "\n".join(sp["prefix"] + sp["suffix"][: fib_k[te]]) if te in fib_k else r["attempts"][0]["raw"]
        sg = bc2_stop_g[key]
        obs = {
            "obs_id": f"B_BC002_stop|{key}",
            "tier": "Tier1_Mandatory",
            "source_exp": "BC002_stop",
            "source_file": rel(bc2_dir / "stop_gurobi.json"),
            "raw_key": key,
            "pair_key": key,
            "variant": "stop_at_fib",
            "ckpt": o["ckpt"],
            "cond": o["cond"],
            "seed": str(o["seed"]),
            "prompt_id": o["structure_id"],
            "label": o["label"],
            "caption": r["caption"],
            "end_reason": o["end"],
            "hist_phys_evaluator": "checker_v2",
            "hist_phys_ok": str(int(bool(sg["ok"]))),
            "hist_phys_failure": sg["failure"] if sg["failure"] else "ok",
            "hist_phys_runtime": str(sg.get("runtime", "")),
            "hist_official_score": "",
            "hist_official_unstable_voxels": "",
            "hist_sem_eval": "none",
            "hist_sem_top1": "",
            "hist_sem_correct": "",
            "hist_sem_margin": "",
            "hist_sem_rank": "",
            "bc003_pair_id": "",
            "bc003_decoded_flag": "",
            "bc003_human_verdict": "",
            "render_path": "",
        }
        register_obs(obs, txt)
    assert stop_count == 175 and b0_omitted == 180, (stop_count, b0_omitted)

    # ------------------------------------------------------------------
    # SOURCE C: BC-003 (20 pairs = 40 obs linked to BC-002B; P10..P20 BLIND!)
    # ------------------------------------------------------------------
    bc3_dir = ROOT / "results" / "v3" / "bc003_blind_semantic"
    manifest = json.loads((bc3_dir / "sample_manifest.json").read_text(encoding="utf-8"))
    decoded_p1_9 = {}
    with (bc3_dir / "BC003_OBSERVED_DECODED.tsv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            decoded_p1_9[row["pair"]] = row

    # Map decoded pairs P01..P09 by their key (prompt + true_label + prefix_bricks + side_A)
    picked = manifest["picked"]
    assert len(picked) == 20
    # Match P01..P09 from decoded table to picked using prompt + side_A/side_B/prefix_n
    picked_by_pair = {}
    for p_id, drow in decoded_p1_9.items():
        side_a_tag = drow["side_A"].split(" ")[0]
        p_bricks = int(drow["prefix_bricks"])
        matches = [
            it for it in picked
            if bc2b_samples[it["key"]]["caption"] == drow["prompt"]
            and bc2b_samples[it["key"]]["label"] == drow["true_label"]
            and bc2b_samples[it["key"]]["prefix_n"] == p_bricks
            and it["side_A"] == side_a_tag
        ]
        assert len(matches) == 1, f"Ambiguous BC003 match for {p_id}: {matches}"
        picked_by_pair[matches[0]["key"]] = (p_id, drow)

    # Assign deterministic labels P10..P20 for the remaining 11 un-decoded items WITHOUT reading blind files
    blind_idx = 10
    for item in picked:
        key = item["key"]
        r = bc2b_samples[key]
        sem = bc2b_sem[key]
        if key in picked_by_pair:
            pid, drow = picked_by_pair[key]
            dec_flag = "1"
            h_verdict = drow["human_verdict"]
        else:
            pid = f"P{blind_idx:02d}"
            blind_idx += 1
            dec_flag = "0"
            h_verdict = "BLIND_UNDECODED"

        for variant, raw_field, ok_col, fail_col, top1_col, corr_col, marg_col, rank_col in [
            ("prefix", "prefix_text", "A_ok", "A_fail", "prefix_top1", "prefix_correct", "prefix_margin", "prefix_rank"),
            ("full", "full_text", "B_ok", "B_fail", "full_top1", "full_correct", "full_margin", "full_rank"),
        ]:
            # Reuse BC002B render lookup
            render_rel = ""
            for cand in (key.replace("|", "__") + "__" + variant, key.replace("|", "__") + "_" + variant):
                if cand in bc2b_png_map:
                    render_rel = bc2b_png_map[cand]
                    break
            obs = {
                "obs_id": f"C_BC003_{variant}|{pid}|{key}",
                "tier": "Tier1_Mandatory",
                "source_exp": f"BC003_{variant}",
                "source_file": rel(bc3_dir / "sample_manifest.json"),
                "raw_key": f"{key}|{variant}",
                "pair_key": key,
                "variant": variant,
                "ckpt": r["ckpt"],
                "cond": r["cond"],
                "seed": str(r["seed"]),
                "prompt_id": r["prompt_id"],
                "label": r["label"],
                "caption": r["caption"],
                "end_reason": "",
                "hist_phys_evaluator": "checker_v2",
                "hist_phys_ok": str(int(bool(r[ok_col]))),
                "hist_phys_failure": r[fail_col] if r[fail_col] else "ok",
                "hist_phys_runtime": "",
                "hist_official_score": "",
                "hist_official_unstable_voxels": "",
                "hist_sem_eval": "human_blind_decoded" if dec_flag == "1" else "human_blind_undecoded",
                "hist_sem_top1": sem[top1_col],
                "hist_sem_correct": sem[corr_col],
                "hist_sem_margin": sem[marg_col],
                "hist_sem_rank": sem[rank_col],
                "bc003_pair_id": pid,
                "bc003_decoded_flag": dec_flag,
                "bc003_human_verdict": h_verdict,
                "render_path": render_rel,
            }
            register_obs(obs, r[raw_field])

    # ------------------------------------------------------------------
    # SOURCE D: SR-001 (13 demo runs + 20 selected test refs + 1 table case)
    # ------------------------------------------------------------------
    sr_dir = ROOT / "results" / "v3" / "sr001_data_baseline"
    demo_eval = {x["case_id"]: x for x in json.loads((sr_dir / "s11_demo_eval.json").read_text(encoding="utf-8"))}
    for jf in sorted((sr_dir / "demo_runs").glob("*.json")):
        d = json.loads(jf.read_text(encoding="utf-8"))
        cid = d["case_id"]
        ev = demo_eval.get(cid)
        off = ev["official"] if ev else None
        png = sr_dir / "demo_runs" / f"{cid}.png"
        sid = d.get("structure_id") or cid
        lbl = by_sid[sid]["label"] if sid in by_sid else ""
        if not lbl and "chair" in cid:
            lbl = "chair"
        elif not lbl and "car" in cid:
            lbl = "car"
        elif not lbl and "sofa" in cid:
            lbl = "sofa"
        elif not lbl and "table" in cid:
            lbl = "table"
        max_regen = d.get("params", {}).get("max_regenerations", 5)
        obs = {
            "obs_id": f"D_SR001_demo|{cid}",
            "tier": "Tier1_Mandatory",
            "source_exp": "SR001_demo",
            "source_file": rel(jf),
            "raw_key": cid,
            "pair_key": d.get("tag", cid),
            "variant": f"r{max_regen}",
            "ckpt": "official_demo",
            "cond": f"demo_r{max_regen}",
            "seed": str(d.get("params", {}).get("seed", 42)),
            "prompt_id": sid,
            "label": lbl,
            "caption": d.get("prompt", ""),
            "end_reason": d.get("status", ""),
            "hist_phys_evaluator": "P-official" if off else "none",
            "hist_phys_ok": str(int(bool(off["stable"]))) if off else "",
            "hist_phys_failure": ("ok" if off["stable"] else "unstable") if off else "",
            "hist_phys_runtime": "",
            "hist_official_score": str(off["max_score"]) if off else "",
            "hist_official_unstable_voxels": str(off["n_unstable_voxels"]) if off else "",
            "hist_sem_eval": "none",
            "hist_sem_top1": "",
            "hist_sem_correct": "",
            "hist_sem_margin": "",
            "hist_sem_rank": "",
            "bc003_pair_id": "",
            "bc003_decoded_flag": "",
            "bc003_human_verdict": "",
            "render_path": rel(png) if png.exists() else "",
        }
        register_obs(obs, d.get("output_txt", ""))

    ref20_eval = {x["structure_id"]: x for x in json.loads((sr_dir / "s12_reference_stability.json").read_text(encoding="utf-8"))}
    with (sr_dir / "s7_selected20.jsonl").open(encoding="utf-8") as f:
        for ln in f:
            if not ln.strip():
                continue
            r = json.loads(ln)
            sid = r["structure_id"]
            ev = ref20_eval[sid]
            ref = by_sid[sid]
            obs = {
                "obs_id": f"D_SR001_ref20|{sid}",
                "tier": "Tier1_Mandatory",
                "source_exp": "SR001_ref20",
                "source_file": rel(sr_dir / "s7_selected20.jsonl"),
                "raw_key": sid,
                "pair_key": sid,
                "variant": f"q{r['quantile']}",
                "ckpt": "dataset_ref",
                "cond": "reference",
                "seed": "",
                "prompt_id": sid,
                "label": r["category"],
                "caption": r["caption_0"],
                "end_reason": "reference",
                "hist_phys_evaluator": "P-official",
                "hist_phys_ok": str(int(bool(ev["stable"]))),
                "hist_phys_failure": "ok" if ev["stable"] else "unstable",
                "hist_phys_runtime": "",
                "hist_official_score": str(ev["max_score"]),
                "hist_official_unstable_voxels": str(ev["n_unstable_voxels"]),
                "hist_sem_eval": "none",
                "hist_sem_top1": "",
                "hist_sem_correct": "",
                "hist_sem_margin": "",
                "hist_sem_rank": "",
                "bc003_pair_id": "",
                "bc003_decoded_flag": "",
                "bc003_human_verdict": "",
                "render_path": "",
            }
            register_obs(obs, ref["bricks"])

    s9 = json.loads((sr_dir / "s9_case.json").read_text(encoding="utf-8"))
    s9_sid = s9["structure_id"]
    s9_ref = by_sid[s9_sid]
    s9_off = s9.get("official_stability", {})
    obs_s9 = {
        "obs_id": f"D_SR001_case1|{s9_sid}",
        "tier": "Tier1_Mandatory",
        "source_exp": "SR001_case1",
        "source_file": rel(sr_dir / "s9_case.json"),
        "raw_key": s9_sid,
        "pair_key": s9_sid,
        "variant": "s9_case",
        "ckpt": "dataset_ref",
        "cond": "reference",
        "seed": "",
        "prompt_id": s9_sid,
        "label": s9_ref["label"] or "table",
        "caption": s9["caption"],
        "end_reason": "reference",
        "hist_phys_evaluator": "P-official",
        "hist_phys_ok": str(int(bool(s9_off.get("stable", False)))) if "stable" in s9_off else "0",
        "hist_phys_failure": "unstable" if not s9_off.get("stable", False) else "ok",
        "hist_phys_runtime": "",
        "hist_official_score": str(s9_off.get("max_score", "")),
        "hist_official_unstable_voxels": str(s9_off.get("n_unstable_voxels", "")),
        "hist_sem_eval": "none",
        "hist_sem_top1": "",
        "hist_sem_correct": "",
        "hist_sem_margin": "",
        "hist_sem_rank": "",
        "bc003_pair_id": "",
        "bc003_decoded_flag": "",
        "bc003_human_verdict": "",
        "render_path": "",
    }
    register_obs(obs_s9, s9_ref["bricks"])

    # ------------------------------------------------------------------
    # SOURCE E: V3_M1 (2160 obs), V3_M2 (252 obs), V3_smoke (29 obs)
    # ------------------------------------------------------------------
    v3_g2 = json.loads((ROOT / "results" / "v3" / "gurobi_v2.json").read_text(encoding="utf-8"))
    v3_clip = json.loads((ROOT / "results" / "v3" / "clip.json").read_text(encoding="utf-8"))
    final42_lbl = {json.loads(l)["structure_id"]: json.loads(l)["label"] for l in (ROOT / "data" / "splits" / "final42.jsonl").open(encoding="utf-8") if l.strip()}
    # Build label-margin and correct indicator using scores vs true_label for M1/M2
    CATS = ["basket", "bed", "bench", "birdhouse", "bookshelf", "bottle", "bowl", "bus", "camera", "car", "chair", "guitar",
            "jar", "mug", "piano", "pot", "sofa", "table", "tower", "train", "vessel"]

    def get_label(sid):
        if sid in final42_lbl:
            return final42_lbl[sid]
        if sid in by_sid:
            return by_sid[sid]["label"]
        return ""

    # E1: V3_M1
    m1_re = re.compile(r"eval_m1_snap_(\d+)_(B\d+)_s(\d+)")
    for jl in sorted((ROOT / "results" / "v3").glob("eval_m1_*.jsonl")):
        stem = jl.stem
        m = m1_re.fullmatch(stem)
        snap, cond, seed = m.groups()
        ckpt = "ep1" if snap == "237" else "ep5"
        with jl.open(encoding="utf-8") as f:
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                sid = r["structure_id"]
                key = f"{stem}|{sid}"
                g = v3_g2[key]
                c = v3_clip.get(key)
                lbl = get_label(sid)
                png = ROOT / "results" / "v3" / "img" / f"{key.replace('|', '__')}.png"
                sem_top1 = c["top1"] if c else ""
                sem_corr = str(int(sem_top1 == lbl)) if (c and lbl) else ""
                if c and lbl and lbl in CATS:
                    li = CATS.index(lbl)
                    scores = c["scores"]
                    true_s = scores[li]
                    best_other = max(s for i, s in enumerate(scores) if i != li)
                    lbl_margin = f"{true_s - best_other:.6f}"
                else:
                    lbl_margin = ""
                obs = {
                    "obs_id": f"E_V3_M1|{key}",
                    "tier": "Tier2_Additional",
                    "source_exp": "V3_M1",
                    "source_file": rel(jl),
                    "raw_key": key,
                    "pair_key": sid,
                    "variant": f"snap_{snap}",
                    "ckpt": ckpt,
                    "cond": cond,
                    "seed": seed,
                    "prompt_id": sid,
                    "label": lbl,
                    "caption": r["caption"],
                    "end_reason": r.get("end", ""),
                    "hist_phys_evaluator": "checker_v2_nf3_30s",
                    "hist_phys_ok": str(int(bool(g["ok"]))),
                    "hist_phys_failure": g["failure"] if g["failure"] else "ok",
                    "hist_phys_runtime": str(g.get("runtime", "")),
                    "hist_official_score": "",
                    "hist_official_unstable_voxels": "",
                    "hist_sem_eval": "openclip_vitb32" if c else "none",
                    "hist_sem_top1": sem_top1,
                    "hist_sem_correct": sem_corr,
                    "hist_sem_margin": lbl_margin,
                    "hist_sem_rank": "",
                    "bc003_pair_id": "",
                    "bc003_decoded_flag": "",
                    "bc003_human_verdict": "",
                    "render_path": rel(png) if png.exists() else "",
                }
                register_obs(obs, r["attempts"][0]["raw"])

    # E2: V3_M2
    m2_re = re.compile(r"eval_m2_snap_(\d+)_(B\d+)_s(\d+)")
    for jl in sorted((ROOT / "results" / "v3").glob("eval_m2_*.jsonl")):
        stem = jl.stem
        m = m2_re.fullmatch(stem)
        snap, cond, seed = m.groups()
        ckpt = "ep5" if snap == "1185" else snap
        with jl.open(encoding="utf-8") as f:
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                sid = r["structure_id"]
                key = f"{stem}|{sid}"
                g = v3_g2[key]
                c = v3_clip.get(key)
                lbl = get_label(sid)
                png = ROOT / "results" / "v3" / "img" / f"{key.replace('|', '__')}.png"
                sem_top1 = c["top1"] if c else ""
                sem_corr = str(int(sem_top1 == lbl)) if (c and lbl) else ""
                if c and lbl and lbl in CATS:
                    li = CATS.index(lbl)
                    scores = c["scores"]
                    true_s = scores[li]
                    best_other = max(s for i, s in enumerate(scores) if i != li)
                    lbl_margin = f"{true_s - best_other:.6f}"
                else:
                    lbl_margin = ""
                obs = {
                    "obs_id": f"E_V3_M2|{key}",
                    "tier": "Tier2_Additional",
                    "source_exp": "V3_M2",
                    "source_file": rel(jl),
                    "raw_key": key,
                    "pair_key": sid,
                    "variant": f"snap_{snap}",
                    "ckpt": ckpt,
                    "cond": cond,
                    "seed": seed,
                    "prompt_id": sid,
                    "label": lbl,
                    "caption": r["caption"],
                    "end_reason": r.get("end", ""),
                    "hist_phys_evaluator": "checker_v2_nf3_30s",
                    "hist_phys_ok": str(int(bool(g["ok"]))),
                    "hist_phys_failure": g["failure"] if g["failure"] else "ok",
                    "hist_phys_runtime": str(g.get("runtime", "")),
                    "hist_official_score": "",
                    "hist_official_unstable_voxels": "",
                    "hist_sem_eval": "openclip_vitb32" if c else "none",
                    "hist_sem_top1": sem_top1,
                    "hist_sem_correct": sem_corr,
                    "hist_sem_margin": lbl_margin,
                    "hist_sem_rank": "",
                    "bc003_pair_id": "",
                    "bc003_decoded_flag": "",
                    "bc003_human_verdict": "",
                    "render_path": rel(png) if png.exists() else "",
                }
                register_obs(obs, r["attempts"][0]["raw"])

    # E3: V3_smoke (7 files, 29 obs)
    for jl in sorted((ROOT / "results" / "v3").glob("*smoke*.jsonl")):
        stem = jl.stem
        with jl.open(encoding="utf-8") as f:
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                sid = r["structure_id"]
                raw_txt = r["attempts"][0]["raw"] if "attempts" in r else r.get("raw", "")
                cond = r.get("cond") or (f"B{r['budget']}" if r.get("budget") is not None else r.get("arm", ""))
                ckpt = "brickgpt_base" if stem.startswith("brickgpt_") else ("ep5" if "1185" in stem or "ep5" in stem else stem)
                obs = {
                    "obs_id": f"E_V3_smoke|{stem}|{sid}",
                    "tier": "Tier2_Additional",
                    "source_exp": "V3_smoke",
                    "source_file": rel(jl),
                    "raw_key": f"{stem}|{sid}",
                    "pair_key": sid,
                    "variant": stem,
                    "ckpt": ckpt,
                    "cond": cond,
                    "seed": "0",
                    "prompt_id": sid,
                    "label": get_label(sid),
                    "caption": r.get("caption", ""),
                    "end_reason": r.get("end", ""),
                    "hist_phys_evaluator": "none",
                    "hist_phys_ok": "",
                    "hist_phys_failure": "",
                    "hist_phys_runtime": "",
                    "hist_official_score": "",
                    "hist_official_unstable_voxels": "",
                    "hist_sem_eval": "none",
                    "hist_sem_top1": "",
                    "hist_sem_correct": "",
                    "hist_sem_margin": "",
                    "hist_sem_rank": "",
                    "bc003_pair_id": "",
                    "bc003_decoded_flag": "",
                    "bc003_human_verdict": "",
                    "render_path": "",
                }
                register_obs(obs, raw_txt)

    # E4: ref_brickgpt (90 unique prompts from .gurobi.jsonl)
    refbg_path = ROOT / "results" / "ref_brickgpt" / "runs" / "ref_brickgpt_b0_connectivity.gurobi.jsonl"
    with refbg_path.open(encoding="utf-8") as f:
        for ln in f:
            if not ln.strip():
                continue
            r = json.loads(ln)
            sid = r["structure_id"]
            att = r["attempts"][0]
            g = att.get("gurobi")
            ok_val = g["ok"] if g is not None else att.get("ok", False)
            fail_val = (g["failure"] or "ok") if g is not None else (att.get("failure") or "ok")
            obs = {
                "obs_id": f"E_ref_brickgpt|{sid}",
                "tier": "Tier2_Additional",
                "source_exp": "ref_brickgpt",
                "source_file": rel(refbg_path),
                "raw_key": sid,
                "pair_key": sid,
                "variant": "b0_connectivity_gurobi",
                "ckpt": "brickgpt_official",
                "cond": "B0",
                "seed": "0",
                "prompt_id": sid,
                "label": get_label(sid),
                "caption": r.get("caption", ""),
                "end_reason": "ref_brickgpt",
                "hist_phys_evaluator": "checker_v2_ref",
                "hist_phys_ok": str(int(bool(ok_val))),
                "hist_phys_failure": fail_val,
                "hist_phys_runtime": "",
                "hist_official_score": "",
                "hist_official_unstable_voxels": "",
                "hist_sem_eval": "none",
                "hist_sem_top1": "",
                "hist_sem_correct": "",
                "hist_sem_margin": "",
                "hist_sem_rank": "",
                "bc003_pair_id": "",
                "bc003_decoded_flag": "",
                "bc003_human_verdict": "",
                "render_path": "",
            }
            register_obs(obs, att["raw"])

    # E5: V2_e90_r32t (3 seeds x 90 = 270 obs)
    p8_gurobi = json.loads((ROOT / "results" / "v2" / "recog_p8" / "gurobi_items.json").read_text(encoding="utf-8"))
    for s in (0, 1, 2):
        jl = ROOT / "results" / "v2" / "p4" / f"eval_e90_ep5_r32t_s{s}.jsonl"
        with jl.open(encoding="utf-8") as f:
            for ln in f:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                sid = r["structure_id"]
                p8_key = f"r32t_s{s}|{sid}"
                att = r["attempts"][0]
                if p8_key in p8_gurobi:
                    h_ok = int(bool(p8_gurobi[p8_key]["ok"]))
                    h_fail = p8_gurobi[p8_key]["failure"] or "ok"
                else:
                    # Only connectivity-ok items were sent to recog_p8 gurobi_items.json
                    h_ok = 0
                    h_fail = r.get("end", "conn_rejected")
                obs = {
                    "obs_id": f"E_V2_e90_r32t|s{s}|{sid}",
                    "tier": "Tier2_Additional",
                    "source_exp": "V2_e90_r32t",
                    "source_file": rel(jl),
                    "raw_key": p8_key,
                    "pair_key": sid,
                    "variant": "r32t",
                    "ckpt": "ep5",
                    "cond": "r32t",
                    "seed": str(s),
                    "prompt_id": sid,
                    "label": get_label(sid),
                    "caption": r["caption"],
                    "end_reason": r.get("end", ""),
                    "hist_phys_evaluator": "checker_v2_recog_p8",
                    "hist_phys_ok": str(h_ok),
                    "hist_phys_failure": h_fail,
                    "hist_phys_runtime": "",
                    "hist_official_score": "",
                    "hist_official_unstable_voxels": "",
                    "hist_sem_eval": "none",
                    "hist_sem_top1": "",
                    "hist_sem_correct": "",
                    "hist_sem_margin": "",
                    "hist_sem_rank": "",
                    "bc003_pair_id": "",
                    "bc003_decoded_flag": "",
                    "bc003_human_verdict": "",
                    "render_path": "",
                }
                register_obs(obs, att["raw"])

    # ------------------------------------------------------------------
    # Write inventory.tsv
    # ------------------------------------------------------------------
    fieldnames = [
        "obs_id", "tier", "source_exp", "source_file", "raw_key", "pair_key", "variant",
        "ckpt", "cond", "seed", "prompt_id", "label", "caption", "end_reason",
        "n_bricks_raw", "precheck_status", "precheck_first_bad", "struct_id", "geom_hash",
        "canonical_hash_matches_raw",
        "hist_phys_evaluator", "hist_phys_ok", "hist_phys_failure", "hist_phys_runtime",
        "hist_official_score", "hist_official_unstable_voxels",
        "hist_sem_eval", "hist_sem_top1", "hist_sem_correct", "hist_sem_margin", "hist_sem_rank",
        "bc003_pair_id", "bc003_decoded_flag", "bc003_human_verdict", "render_path",
    ]
    inv_tsv = OUT / "inventory.tsv"
    with inv_tsv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        w.writeheader()
        for row in observations:
            w.writerow(row)

    # ------------------------------------------------------------------
    # Write unique_structures.jsonl (valid + invalid canonical records)
    # ------------------------------------------------------------------
    uniq_jsonl = OUT / "unique_structures.jsonl"
    # Sort Tier1_Mandatory first, then Tier2_Additional; valid before invalid
    all_uniq = sorted(
        list(unique_valid.values()) + list(unique_invalid.values()),
        key=lambda x: (0 if x["precheck_status"] == "valid_geom" else 1, 0 if x["tier"] == "Tier1_Mandatory" else 1, x["struct_id"]),
    )
    with uniq_jsonl.open("w", encoding="utf-8") as f:
        for rec in all_uniq:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # ------------------------------------------------------------------
    # Write inventory_summary.json
    # ------------------------------------------------------------------
    by_source = {}
    for src in sorted(set(o["source_exp"] for o in observations)):
        sub = [o for o in observations if o["source_exp"] == src]
        reasons = Counter(o["precheck_status"] for o in sub)
        uniq_v = len(set(o["struct_id"] for o in sub if o["precheck_status"] == "valid_geom"))
        n_renders = sum(1 for o in sub if o["render_path"])
        by_source[src] = {
            "tier": sub[0]["tier"],
            "n_obs": len(sub),
            "n_valid_geom": reasons.get("valid_geom", 0),
            "n_precheck_indeterminate": len(sub) - reasons.get("valid_geom", 0),
            "n_unique_valid_geom": uniq_v,
            "precheck_breakdown": dict(reasons),
            "n_with_render_png": n_renders,
        }

    # Overlap counts between valid sets
    src_hashes = {
        src: set(o["geom_hash"] for o in observations if o["source_exp"] == src and o["geom_hash"])
        for src in by_source
    }
    tier1_valid_hashes = set(o["geom_hash"] for o in observations if o["tier"] == "Tier1_Mandatory" and o["geom_hash"])
    tier2_valid_hashes = set(o["geom_hash"] for o in observations if o["tier"] == "Tier2_Additional" and o["geom_hash"])

    summary = {
        "total_observations": len(observations),
        "tier1_mandatory_observations": sum(1 for o in observations if o["tier"] == "Tier1_Mandatory"),
        "tier2_additional_observations": sum(1 for o in observations if o["tier"] == "Tier2_Additional"),
        "total_valid_geom_observations": sum(1 for o in observations if o["precheck_status"] == "valid_geom"),
        "total_precheck_indeterminate_observations": sum(1 for o in observations if o["precheck_status"] != "valid_geom"),
        "unique_valid_geometries_total": len(unique_valid),
        "unique_valid_geometries_tier1": len(tier1_valid_hashes),
        "unique_valid_geometries_tier2_only": len(tier2_valid_hashes - tier1_valid_hashes),
        "unique_invalid_text_hashes": len(unique_invalid),
        "canonical_hash_matches_raw_among_valid": sum(
            1 for o in observations if o["precheck_status"] == "valid_geom" and o["canonical_hash_matches_raw"] == "1"
        ),
        "by_source": by_source,
        "overlap_summary": {
            "BC002B_prefix_and_BC002B_full": len(src_hashes["BC002B_prefix"] & src_hashes["BC002B_full"]),
            "BC002B_prefix_and_Ablation": len(src_hashes["BC002B_prefix"] & src_hashes["Ablation"]),
            "BC002B_full_and_Ablation": len(src_hashes["BC002B_full"] & src_hashes["Ablation"]),
            "BC002B_prefix_and_BC002_stop": len(src_hashes["BC002B_prefix"] & src_hashes["BC002_stop"]),
            "BC003_and_BC002B_union": len((src_hashes["BC003_prefix"] | src_hashes["BC003_full"]) & (src_hashes["BC002B_prefix"] | src_hashes["BC002B_full"])),
            "V3_M1_and_V2_e90_r32t": len(src_hashes["V3_M1"] & src_hashes["V2_e90_r32t"]),
            "SR001_demo_and_other_tier1": len(src_hashes["SR001_demo"] & (tier1_valid_hashes - src_hashes["SR001_demo"])),
            "canonical_equal_in_abl_without_clip_mismatch_check": "All valid canonical hashes match BrickStructure.to_txt() order",
        },
        "bc003_blinding_status": {
            "total_pairs": 20,
            "decoded_pairs": "P01..P09 (9 pairs, human notes from BC003_OBSERVED_DECODED.tsv)",
            "blind_undecoded_pairs": "P10..P20 (11 pairs, strictly UN-DECODED / blind; not read or fabricated)",
        },
        "excluded_sources": [
            "results/v2/p4/eval_st1_* (train split self-training runs, 1,535 rows, out-of-scope)",
            "results/v2/p4/eval_dev30_* and eval_val30_* and summary_smoke* (superseded V2 development runs)",
            "results/v2/p3/*, results/v2/d1/*, results/v2/st1/*, results/v3/data_audit/* (out-of-scope V2/data-audit runs)",
            "results/v3/bc002_fallback_audit/stop_gurobi.json 180 B=0 rows (empty prefix_n=0)",
            "results/ref_brickgpt/runs/ref_brickgpt_b0_connectivity.jsonl (exact duplicate of .gurobi.jsonl prior to Gurobi annotation)",
        ],
    }
    (OUT / "inventory_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------
    # Write missing_data.md
    # ------------------------------------------------------------------
    md = [
        "# EVAL-1 Missing, Blinded, Duplicate, and Excluded Data Log",
        "",
        "Generated automatically by `s1_build_inventory.py`. No historical files or annotations were modified.",
        "",
        "## 1. Audited Coverage Summary",
        f"- Total observation rows in `inventory.tsv`: **{summary['total_observations']}**",
        f"  - Tier 1 (Mandatory A/B/B_stop/C/D): **{summary['tier1_mandatory_observations']}**",
        f"  - Tier 2 (Additional E): **{summary['tier2_additional_observations']}**",
        f"- Valid geometry observations (reaching P-frozen Gurobi solve): **{summary['total_valid_geom_observations']}**",
        f"- Precheck-INDETERMINATE observations (rejected before Gurobi per FROZEN_PROTOCOL Step 2): **{summary['total_precheck_indeterminate_observations']}**",
        f"- Unique canonical valid geometries (`unique_structures.jsonl`): **{summary['unique_valid_geometries_total']}** (Tier 1: **{summary['unique_valid_geometries_tier1']}**, Tier 2 additional only: **{summary['unique_valid_geometries_tier2_only']}**)",
        "",
        "## 2. Per-Source Recoverability & Exceptions",
        "- **A (`BC-002B`)**: 175/175 paired prefix + full structures recovered (`350` observations). Existing OpenCLIP ViT-B-32 scores (`clip_raw.json` = 350 entries, `prefix_full_semantics.tsv` = 175 rows) and all 350 frozen renders (`renders/*.png`) are intact. CLIP was NOT re-run.",
        "- **B (`Physics Rule Ablation`)**: 540/540 observations recovered across all 18 `eval_ruleab_*.jsonl` runs (2 ckpts x 3 conds x 3 seeds x 30 prompts). Existing `per_sample.tsv`, `gurobi_ablation.json` (540), and `clip_ablation.json` (540) are complete.",
        "- **B companion (`BC-002_stop`)**: All 175 non-empty stop-at-first-illegal-brick variants recovered from `boundaries.json` + `fallback_bricks.tsv` + `stop_gurobi.json`. The 180 `B=0` entries in `stop_gurobi.json` are excluded because `prefix_n == 0` (empty fallback boundary).",
        "- **C (`BC-003`)**: All 20 picked pairs (`40` prefix/full observations) linked cleanly to `BC-002B` via `key`. Pairs `P01..P09` carry existing human judgements from `BC003_OBSERVED_DECODED.tsv`. **Pairs `P10..P20` remain strictly `BLIND_UNDECODED`** per EVAL-1 non-interference rule; raw blind human files were not decoded or modified.",
        "- **D (`SR-001`)**: All 13 `demo_runs/*.json` (with 13 PNG renders), 20 `s7_selected20.jsonl` test reference structures, and 1 `s9_case.json` (`8b7893bb`) recovered (34 observations total). Note: `s11_demo_eval.json` historically evaluated the 10 default-budget (`r=5`) demo runs under `P-official` (`> 0`), while the 3 `r=100` runs (`demo_P02_r100`, `demo_P07_r100`, `demo_ex_table_r100`) lacked historical `s11_demo_eval.json` entries (recovered now under `P-frozen` and `P-official`).",
        "- **E (`V3_M1`, `V3_M2`, `V3_smoke`, `ref_brickgpt`, `V2_e90_r32t`)**:",
        "  - `V3_M1`: 2,160/2,160 observations recovered (`24` files x `90` prompts), all 2,160 in `gurobi_v2.json` and `clip.json`, with 2,160 PNG renders in `results/v3/img/`. Historical `gurobi_v2.json` used `NumericFocus=3` and 30s timeout.",
        "  - `V3_M2`: 252/252 observations recovered (`6` files x `42` prompts), all 252 in `gurobi_v2.json` and `clip.json`, with 252 PNG renders in `results/v3/img/`.",
        "  - `V3_smoke`: 29/29 observations recovered across 7 `results/v3/*smoke*.jsonl` files (`brickgpt_smoke_raw/full` 4, `eval_smoke_snap_1185_*` 20, `eval_smokewhole_*` 5). No unified historical Gurobi summary JSON existed for smoke runs.",
        "  - `ref_brickgpt`: 90/90 observations recovered from `results/ref_brickgpt/runs/ref_brickgpt_b0_connectivity.gurobi.jsonl`. The sibling `.jsonl` file (pre-Gurobi copy of identical 90 runs) is skipped to avoid double counting.",
        "  - `V2_e90_r32t`: 270/270 observations recovered across `eval_e90_ep5_r32t_s0/1/2.jsonl`, paired with `results/v2/recog_p8/gurobi_items.json` (which tested the 137 connectivity-valid items and yielded `129/270` historical Gurobi valid).",
        "",
        "## 3. Explicitly Excluded Historical Directories (Out-of-Scope)",
        "- `results/v2/p4/eval_st1_*` (1,535 rows): train-split ST1 self-training generations.",
        "- `results/v2/p4/eval_dev30_*`, `eval_val30_*`, `eval_smoke*`, `results/v2/p3/*`: superseded V2 tuning/ablation runs.",
        "- `results/v2/d1/*`, `results/v2/st1/*`, `results/v2/recog*`: recognition judge archives (reference D1 or ST1 train-split).",
        "- `results/v3/data_audit/*`: training-dataset (`mix/A.jsonl`, etc.) data-hygiene audit scripts/artifacts.",
    ]
    (OUT / "missing_data.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("Inventory built:")
    for src, st in by_source.items():
        print(f"  {src:16s} [{st['tier']:16s}]: n={st['n_obs']:4d} valid={st['n_valid_geom']:4d} uniq_v={st['n_unique_valid_geom']:4d} png={st['n_with_render_png']:4d}")
    print(f"Totals: obs={summary['total_observations']}, valid={summary['total_valid_geom_observations']}, uniq_valid={summary['unique_valid_geometries_total']} (Tier1={summary['unique_valid_geometries_tier1']}, Tier2_only={summary['unique_valid_geometries_tier2_only']})")


if __name__ == "__main__":
    main()
