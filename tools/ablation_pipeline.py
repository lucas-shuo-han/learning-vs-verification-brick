"""Unattended, resumable driver for the R2 rule ablation: wait -> fetch -> verify -> metrics -> report.

Why a driver instead of ad-hoc commands
--------------------------------------
Everything after the GPU run has to survive an interrupted local session (a hibernate, a tool
timeout, a closed terminal).  So each stage is a separate process, its result is recorded in
PIPELINE_STATE.json, and re-running the driver skips stages already marked ok.  Nothing here
re-submits a Kaggle job and nothing touches a frozen result.

Stages
------
  wait    poll `kernels status` every 90 s, then download /kaggle/working regardless of how the
          kernel ended (a run that stopped on its own budget still has usable partial results)
  verify  integrity: 18 eval files x 30 rows = 540 outputs, smoke gate, per-run metadata
  gurobi  corrected-protocol Gurobi on every final structure (a `checker_error` stays "unresolved")
  render  frozen four-view renderer (`tools/render4.py`)
  clip    frozen OpenCLIP ViT-B-32 laion2b_s34b_b79k, no recalibration
  analyze three core figures, prompt-clustered paired bootstrap, interaction change
  report  REPORT_ABLATION.md (Chinese), assembled from the artifacts above

  python tools/ablation_pipeline.py --stage all --slug brickexp-abl-run1
  python tools/ablation_pipeline.py --stage gurobi          # resume just one stage
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import kaggle_rule_ablation as K  # noqa: E402

RES = K.RES
HERE = RES  # gaps/results live here
STATE = RES / "PIPELINE_STATE.json"
LOGS = RES / "pipeline_logs"
OUT_DIR = RES / "kaggle_output"
PY = sys.executable

STAGES = ["wait", "verify", "gurobi", "failmodes", "render", "clip", "analyze", "report"]
# v1 (seed 0 only) is kept in archive/; the authoritative report for the completed matrix is v2.
REPORT_NAME = "REPORT_ABLATION_v2.md"


# ---------------------------------------------------------------- state

def load_state() -> dict:
    if STATE.exists():
        try:
            return json.loads(STATE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"stages": {}, "log": []}


def save_state(st: dict, stage: str, ok: bool, note: str = ""):
    st.setdefault("stages", {})[stage] = {
        "ok": bool(ok), "note": note[:400], "when": time.strftime("%Y-%m-%d %H:%M:%S")}
    st.setdefault("log", []).append(f"{time.strftime('%H:%M:%S')} {stage} {'ok' if ok else 'FAIL'} {note[:200]}")
    STATE.write_text(json.dumps(st, indent=1, ensure_ascii=False), encoding="utf-8")


def say(*a):
    msg = " ".join(str(x) for x in a)
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    with open(LOGS / "driver.log", "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}\n")


def run(cmd, tag, timeout=None):
    """Run a stage as a child process; its whole output is kept even if it fails."""
    LOGS.mkdir(parents=True, exist_ok=True)
    say("$", " ".join(str(c) for c in cmd))
    t = time.time()
    with open(LOGS / f"{tag}.log", "w", encoding="utf-8") as f:
        rc = subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT,
                            cwd=str(ROOT), timeout=timeout).returncode
    say(f"{tag}: rc={rc} {time.time() - t:.0f}s -> {LOGS / (tag + '.log')}")
    return rc


# ---------------------------------------------------------------- stages

def stage_wait(slug: str, poll_s: int = 90, max_min: float = 170.0):
    """Poll until the kernel is no longer QUEUED/RUNNING, then download.  Never re-pushes."""
    st = load_state()
    t0 = time.time()
    last = None
    state = "unknown"
    while True:
        rc, out = K.sh_kaggle("kernels", "status", f"{K.USER}/{slug}", check=False)
        low = out.lower()
        state = next((s for s in ("complete", "error", "cancel", "running", "queued", "not found")
                      if s in low), "unknown")
        if state != last:
            say(f"kernel state -> {state.upper()} at {(time.time() - t0) / 60:.0f} min of polling")
            last = state
        if state in ("complete", "error", "cancel", "not found"):
            break
        if (time.time() - t0) / 60 > max_min:
            say(f"still {state} after {max_min:.0f} min of polling -- fetching whatever exists")
            state = "timeout"
            break
        time.sleep(poll_s)

    dest = OUT_DIR / slug
    dest.mkdir(parents=True, exist_ok=True)
    K.sh_kaggle("kernels", "output", f"{K.USER}/{slug}", "-p", str(dest), "-o", check=False)
    n = len(list(dest.glob("eval_ruleab_*.jsonl")))
    say(f"downloaded into {dest}: {n} full eval files, "
        f"{len(list(dest.glob('eval_smoke_*.jsonl')))} smoke eval files")
    save_state(st, "wait", True, f"kernel={state} files={n}")
    return state


def _smoke_gate_from_files(dest: Path):
    """Re-check the Stage B acceptance from the downloaded artifacts (not from the log)."""
    problems = []
    sm = sorted(p for p in Path(dest).glob("*/eval_smoke_*.jsonl") if p.is_file())
    if len(sm) != 6:
        problems.append(f"{len(sm)} smoke files, expected 6")
    total = 0
    for f in sm:
        rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        total += len(rows)
        if len(rows) != 5:
            problems.append(f"{f.name}: {len(rows)} rows")
        reasons = {}
        for r in rows:
            for e in (r.get("log") or []):
                reasons[e["res"]] = reasons.get(e["res"], 0) + 1
        if "B50_sup" in f.name and reasons.get("unsupported", 0) == 0:
            problems.append(f"{f.name}: R2-on arm saw no unsupported rejection")
        if "B50_nosup" in f.name and reasons.get("unsupported", 0):
            problems.append(f"{f.name}: R2-off arm still rejected {reasons['unsupported']} as unsupported")
        if "_B0_" in f.name and any(r.get("rejections_used") for r in rows):
            problems.append(f"{f.name}: B0 spent rejections")
    return {"n_smoke_files": len(sm), "smoke_rows": total, "problems": problems}


def _all_eval_files() -> dict:
    """stem -> path for every downloaded full run file, across all batch directories.

    Batches live in separate directories (kaggle_output/<slug>/) so each can be downloaded
    independently; the analysis must not care which batch a run arrived in.
    """
    out = {}
    for d in sorted(p for p in OUT_DIR.iterdir() if p.is_dir()) if OUT_DIR.is_dir() else []:
        for f in sorted(d.glob("eval_ruleab_*.jsonl")):
            if f.stem in out:
                raise SystemExit(f"duplicate run file {f.stem} in {d.name} and {out[f.stem].parent.name}")
            out[f.stem] = f
    return out


def stage_verify(slug: str):
    st = load_state()
    ev = sorted(_all_eval_files().values())
    want = len(K.CKPT_SNAP) * len(K.CONDS) * 3
    per_file, total, missing_bricks = {}, 0, 0
    cells = {}
    for f in ev:
        rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        per_file[f.name] = len(rows)
        total += len(rows)
        for r in rows:
            missing_bricks += int(not (r["attempts"][0].get("raw") or "").strip())
            ident = f.stem.replace("eval_ruleab_", "")
            cells.setdefault(ident, 0)
            cells[ident] += 1
    expected = {f"eval_ruleab_{ck}_{c}_s{sd}"
                for ck in K.CKPT_SNAP for c in K.CONDS for sd in (0, 1, 2)}
    got = {f.stem for f in ev}
    report = {
        "slug": slug,
        "n_eval_files": len(ev), "expected_files": want,
        "outputs": total, "expected_outputs": 540,
        "missing_files": sorted(expected - got),
        "extra_files": sorted(got - expected),
        "rows_per_file_bad": {k: v for k, v in per_file.items() if v != 30},
        "outputs_with_empty_text": missing_bricks,
        "smoke_gate": _smoke_gate_from_files(OUT_DIR),
        "batches": sorted({p.parent.name for p in ev}),
        "final_json": {p.parent.name: json.loads(p.read_text(encoding="utf-8"))
                       for p in OUT_DIR.glob("*/FINAL.json")},
        "error_txt": "".join(f"[{p.parent.name}] {p.read_text(encoding='utf-8', errors='replace')[:800]}"
                             for p in OUT_DIR.glob("*/error.txt")),
        "stopped_budget": "".join(f"[{p.parent.name}] {p.read_text(encoding='utf-8', errors='replace')}"
                                  for p in OUT_DIR.glob("*/STOPPED_BUDGET.txt")),
    }
    (RES / "verify.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    say("verify:", json.dumps({k: report[k] for k in
                               ("n_eval_files", "outputs", "missing_files", "rows_per_file_bad",
                                "outputs_with_empty_text")}))
    if report["smoke_gate"]["problems"]:
        say("SMOKE GATE PROBLEMS:", report["smoke_gate"]["problems"])
    complete = (report["n_eval_files"] == want and total == 540 and not report["rows_per_file_bad"])
    # A balanced 2x3 design is the minimum for the interaction contrast; a partial seed grid is fine
    # as long as every checkpoint x condition cell exists at least once for the *same* seed.
    per_cell = {}
    for f in ev:
        m = re.match(r"^eval_ruleab_(ep\d+)_(B\d+(?:_sup|_nosup)?)_s(\d+)$", f.stem)
        if not m:
            continue
        ck, cond, sd = m.group(1), m.group(2), int(m.group(3))
        per_cell.setdefault((ck, cond), []).append(sd)
    full_seeds = [sd for sd in (0, 1, 2)
                  if all(sd in per_cell.get((ck, c), []) for ck in K.CKPT_SNAP for c in K.CONDS)]
    report["cells"] = {f"{k[0]}|{k[1]}": sorted(v) for k, v in sorted(per_cell.items())}
    report["seeds_with_complete_design"] = full_seeds
    report["n_structures"] = total
    (RES / "verify.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    say(f"complete designs available at seeds: {full_seeds}; per-cell seeds: "
        + json.dumps(report["cells"], ensure_ascii=False))
    usable = bool(full_seeds)
    save_state(st, "verify", usable, f"complete={complete} files={len(ev)} outputs={total} seeds={full_seeds}")
    if not complete:
        say(f"INCOMPLETE MATRIX: {len(ev)}/{want} files, {total}/540 outputs. "
            f"Balanced design available at seed(s) {full_seeds}; the analysis will use exactly those "
            f"and the report will state the shortfall.")
    return usable


def stage_gurobi():
    """Solve every final structure under the corrected protocol; resumable by key.

    Only the seeds that have a *complete* 2x3 design are staged into runs/, so the contrast is
    balanced: averaging one cell over two seeds and its partner over one would bias every contrast.
    Files from incomplete seeds stay in kaggle_output/ and are reported as unfinished.
    """
    st = load_state()
    ver = json.loads((RES / "verify.json").read_text(encoding="utf-8")) if (RES / "verify.json").is_file() else {}
    seeds = ver.get("seeds_with_complete_design") or [0]
    runs = HERE / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    n = kept_out = 0
    for f in sorted(_all_eval_files().values()):
        sd = int(f.stem.rsplit("_s", 1)[1])
        if sd in seeds:
            (runs / f.name).write_bytes(f.read_bytes())
            n += 1
        else:
            kept_out += 1
    say(f"staged {n} run files for seeds {seeds} into {runs}; "
        f"{kept_out} files from incomplete seeds excluded from the balanced design")
    if not n:
        save_state(st, "gurobi", False, "no run files to score")
        return False
    os.environ["ABL_RUNS"] = str(runs)
    rc = run([PY, str(HERE / "gurobi_ablation.py"), "--workers", "8"], "gurobi")
    ok = rc == 0 and (HERE / "gurobi_ablation.json").is_file()
    cnt = {}
    if ok:
        g = json.loads((HERE / "gurobi_ablation.json").read_text(encoding="utf-8"))
        for v in g.values():
            cnt[v.get("failure")] = cnt.get(v.get("failure"), 0) + 1
        say("gurobi verdicts:", json.dumps(cnt))
    save_state(st, "gurobi", ok, f"rc={rc} seeds={seeds} {json.dumps(cnt)}")
    return ok


def _n_expected() -> int:
    """How many structures the balanced design actually contains (not the 540 of the full matrix)."""
    n = 0
    for f in sorted((HERE / "runs").glob("eval_ruleab_*.jsonl")):
        n += sum(1 for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip())
    return n


def stage_failmodes():
    """Offline decomposition of R1-only failures (floating / disconnected / collision / unstable)."""
    st = load_state()
    rc = run([PY, str(HERE / "failure_modes.py")], "failmodes")
    n_exp = _n_expected()
    fm = {}
    p = HERE / "failure_modes.json"
    if p.is_file():
        fm = json.loads(p.read_text(encoding="utf-8")).get("per_structure", {})
    ok = rc == 0 and len(fm) == n_exp > 0
    save_state(st, "failmodes", ok, f"rc={rc} structures={len(fm)} expected={n_exp}")
    return ok


def stage_render():
    st = load_state()
    os.environ["ABL_RUNS"] = str(HERE / "runs")
    rc = run([PY, str(HERE / "render_clip.py"), "--cmd", "render", "--workers", "8"], "render")
    R = json.loads((HERE / "render_ablation.json").read_text(encoding="utf-8")) \
        if (HERE / "render_ablation.json").is_file() else {}
    ok = rc == 0 and len(R) >= _n_expected()
    save_state(st, "render", ok, f"rc={rc} images={len(R)}")
    return ok


def stage_clip():
    st = load_state()
    os.environ["HF_HUB_OFFLINE"] = "1"   # the frozen weights are cached; never download a model
    os.environ["ABL_RUNS"] = str(HERE / "runs")
    rc = run([PY, str(HERE / "render_clip.py"), "--cmd", "clip"], "clip")
    C = json.loads((HERE / "clip_ablation.json").read_text(encoding="utf-8")) \
        if (HERE / "clip_ablation.json").is_file() else {}
    ok = rc == 0 and len(C) >= _n_expected()
    save_state(st, "clip", ok, f"rc={rc} scored={len(C)}")
    return ok


def stage_analyze():
    st = load_state()
    os.environ.pop("ABL_HOME", None)
    os.environ["ABL_RUNS"] = str(HERE / "runs")
    rc = run([PY, str(HERE / "analyze_ablation.py")], "analyze")
    figs = [HERE / f for f in ("fig_validity.png", "fig_joint.png", "fig_semantic.png")]
    ok = rc == 0 and (HERE / "stats_ablation.md").is_file() and all(f.is_file() for f in figs)
    save_state(st, "analyze", ok, f"rc={rc} figs={sum(f.is_file() for f in figs)}/3")
    return ok


def stage_report():
    st = load_state()
    rc = run([PY, str(ROOT / "tools" / "ablation_report.py"), "--out", REPORT_NAME], "report")
    p = RES / REPORT_NAME
    ok = rc == 0 and p.is_file()
    save_state(st, "report", ok, f"rc={rc} -> {p}")
    return ok


# ---------------------------------------------------------------- driver

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["all"] + STAGES)
    ap.add_argument("--slug", default="brickexp-abl-run1")
    ap.add_argument("--force", action="store_true", help="re-run stages already marked ok")
    ap.add_argument("--poll_max_min", type=float, default=170.0)
    a = ap.parse_args()
    LOGS.mkdir(parents=True, exist_ok=True)
    st = load_state()
    say(f"driver start: stage={a.stage} slug={a.slug} python={PY}")
    seq = STAGES if a.stage == "all" else [a.stage]
    for s in seq:
        prev = st.get("stages", {}).get(s, {})
        if prev.get("ok") and not a.force:
            say(f"skip {s} (already ok, {prev.get('when')})")
            continue
        say(f"=== {s}")
        try:
            if s == "wait":
                stage_wait(a.slug, max_min=a.poll_max_min)
            elif s == "verify":
                stage_verify(a.slug)
            elif s == "gurobi":
                stage_gurobi()
            elif s == "failmodes":
                stage_failmodes()
            elif s == "render":
                stage_render()
            elif s == "clip":
                stage_clip()
            elif s == "analyze":
                stage_analyze()
            elif s == "report":
                stage_report()
        except Exception as e:  # noqa: BLE001
            import traceback
            say(f"{s} EXCEPTION {type(e).__name__}: {e}")
            say(traceback.format_exc()[-1200:])
            save_state(st, s, False, f"exception: {type(e).__name__}: {e}")
            if s == "wait":
                return 2
        st = load_state()
        if not st.get("stages", {}).get(s, {}).get("ok"):
            say(f"stage {s} did not succeed -- stopping the chain so the failure is visible")
            return 2
    say("driver finished; final state:", json.dumps(load_state()["stages"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
