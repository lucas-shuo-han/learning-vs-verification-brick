"""Local preflight for the R2 rule ablation.  No Kaggle call, no GPU, no network.

What it actually does (not a smoke test in name only)
-----------------------------------------------------
1. Renders the *shipped* Kaggle kernel source from tools/kaggle_rule_ablation.py and compiles it
   (`ast.parse`) -- so a syntax error costs no GPU time.
2. Best-effort placeholder scan (`__`-markers) and kernel-metadata validation.
3. Executes the rendered kernel module with `ABL_NO_RUN=1` under a fake `/kaggle` tree, then calls
   its own `find_input()` / `verify_inputs()` / `stage_repo()` -- i.e. the real path-resolution code,
   for every mount layout that has actually been observed on Kaggle.
4. Negative tests: a missing adapter, a missing vendor module, and a wrong prompt count must each
   produce a hard stop instead of silently running 540 empty generations.
5. Rule-switch test on the real package: `--no_support` must disable R2 while R1 keeps firing.
6. CLI-surface check through the real module entry point (`python -m ... --help`).
7. Design check: the 2x3x30x3 matrix, the run tags, and that the tag scheme still matches
   analyze_ablation.py's filename regex.

Exit code 0 = every check passed.  Results are written to
results/v3/physics_rule_ablation/preflight.json.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import kaggle_rule_ablation as K  # noqa: E402

RES = K.RES
RESULTS: list[dict] = []
_ENV_SAVE: dict = {}


def rec(name: str, ok: bool, detail: str = "") -> bool:
    RESULTS.append({"check": name, "ok": bool(ok), "detail": str(detail)[:600]})
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" -- {detail}" if detail and not ok else ""))
    return ok


def _link_tree(src: Path, dst: Path) -> None:
    """Clone a directory with hardlinks (falls back to copies) -- 148 MB must not be copied twice."""
    for f in src.rglob("*"):
        if not f.is_file():
            continue
        t = dst / f.relative_to(src)
        t.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(f, t)
        except OSError:
            shutil.copy2(f, t)


def _run_kernel_module(code: str, input_root: Path, out: Path, tmp: Path):
    """Exec the rendered kernel with its entry point disabled; return its namespace."""
    old = {k: os.environ.get(k) for k in ("ABL_NO_RUN", "ABL_OUT", "ABL_TMP", "ABL_INPUT_ROOT")}
    os.environ.update({"ABL_NO_RUN": "1", "ABL_OUT": str(out), "ABL_TMP": str(tmp),
                       "ABL_INPUT_ROOT": str(input_root)})
    ns = {"__name__": "preflight_kernel", "__file__": str(tmp / "main.py")}
    try:
        exec(compile(code, str(tmp / "main.py"), "exec"), ns)
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return ns


def _expect_die(fn, what: str) -> bool:
    try:
        fn()
    except SystemExit as e:
        return rec(what, True, str(e)[:160])
    except Exception as e:  # noqa: BLE001
        return rec(what, False, f"raised {type(e).__name__} instead of SystemExit: {e}")
    return rec(what, False, "did not stop")


def run() -> int:
    t0 = time.time()
    RES.mkdir(parents=True, exist_ok=True)
    print("== 1. render + compile the shipped kernel source")
    try:
        code = K.render_kernel()
        rec("kernel source compiles", True, f"{len(code)} bytes, {code.count(chr(10))} lines")
    except SystemExit as e:
        rec("kernel source compiles", False, str(e)[:400])
        code = None
    except SyntaxError as e:
        rec("kernel source compiles", False, repr(e)[:400])
        code = None

    print("== 2. staged dataset is the one the kernel will verify")
    d, n_files, size = K.build_dataset()
    want = {"brickexp", "vendor", "data", "snaps"}
    rec("dataset has all four top-level dirs", want <= {p.name for p in d.iterdir()},
        sorted(p.name for p in d.iterdir()))
    for ck, snap in K.CKPT_SNAP.items():
        got = {f.name for f in (d / "snaps" / snap).iterdir()}
        rec(f"adapter {ck} -> snaps/{snap} complete",
            {"adapter_config.json", "adapter_model.safetensors"} == got, sorted(got))
        sz = (d / "snaps" / snap / "adapter_model.safetensors").stat().st_size
        rec(f"adapter {ck} weights are ~74 MB", 70_000_000 < sz < 80_000_000, f"{sz} bytes")
    rec("dev30 has exactly 30 prompts",
        len([l for l in (d / K.EVAL_JSONL).read_text(encoding="utf-8").splitlines() if l.strip()]) == K.N_PROMPTS)
    local_size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
    print(f"     local staging: {n_files} files, {local_size} bytes "
          f"(remote copy was 137005942 bytes; `--stage dataset` compares the two)")

    if code is None:
        return _finish(t0, aborted=True)

    print("== 3. real path resolution on both observed mount layouts")
    scratch = Path(tempfile.mkdtemp(prefix="abl_preflight_"))
    # the kernel's stage_repo() sets HF_HOME for its own model cache; keep ours intact
    _ENV_SAVE.clear()
    _ENV_SAVE.update({k: os.environ.get(k) for k in ("HF_HOME", "TOKENIZERS_PARALLELISM")})
    layouts = {
        "flat  /kaggle/input/<slug>": ("brickexp-rule-ablation",),
        "nested /kaggle/input/datasets/<owner>/<slug>": ("datasets", "lucasshuohan",
                                                         "brickexp-rule-ablation"),
    }
    for label, parts in layouts.items():
        slug = re.sub(r"\W+", "_", label)
        base = scratch / ("in_" + slug)
        root = base.joinpath(*parts)
        _link_tree(d, root)
        out = scratch / "out"
        out.mkdir(exist_ok=True)
        tmp = scratch / ("tmp_" + slug)
        tmp.mkdir(exist_ok=True)
        try:
            ns = _run_kernel_module(code, base, out, tmp)
            got_root = ns["find_input"]()
            ok = got_root.resolve() == root.resolve()
            rec(f"find_input {label}", ok, f"got {got_root} want {root}")
            src = ns["verify_inputs"](got_root)
            rec(f"verify_inputs {label}", src["prompts"] == K.N_PROMPTS, json.dumps(src))
            ns["stage_repo"](src)
            repo = Path(ns["REPO"])
            rec(f"stage_repo {label}", all((repo / s).is_dir() for s in ("brickexp", "vendor", "data")),
                sorted(p.name for p in repo.iterdir()) if repo.is_dir() else "no repo")
        except SystemExit as e:
            rec(f"find_input+verify {label}", False, str(e)[:300])
        except Exception as e:  # noqa: BLE001
            rec(f"find_input+verify {label}", False, f"{type(e).__name__}: {e}"[:300])
        finally:  # stage_repo inserts the cloned repo into sys.path and rewrites HF_HOME
            sys.path[:] = [p for p in sys.path if "abl_preflight_" not in p]
            for k, v in _ENV_SAVE.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    print("== 4. fail-fast on a broken dataset (no silent 540-run empty matrix)")
    base_out = scratch / "out"
    base_tmp = scratch / "tmp_neg"
    base_tmp.mkdir(exist_ok=True)
    for label, mutate in (
        ("missing ep5 adapter", lambda r: shutil.rmtree(r / "snaps" / "snap_1185")),
        ("missing vendor brick library",
         lambda r: (r / "vendor/BrickGPT/src/brickgpt/data/brick_library.py").unlink()),
        ("dev30 has 31 prompts",
         lambda r: (r / K.EVAL_JSONL).write_text(
             (d / K.EVAL_JSONL).read_text(encoding="utf-8")
             + (d / K.EVAL_JSONL).read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")),
        ("no dataset mounted at all", None),
    ):
        root = scratch / ("neg_" + re.sub(r"\W+", "_", label)) / "brickexp-rule-ablation"
        if mutate is None:
            root.mkdir(parents=True)
        else:
            _link_tree(d, root)
            mutate(root)
        try:
            ns = _run_kernel_module(code, root.parent, base_out, base_tmp)
            if mutate is None:
                _expect_die(ns["find_input"], f"stops when {label}")
            else:
                _expect_die(lambda ns=ns: ns["verify_inputs"](ns["find_input"]()), f"stops when {label}")
        except Exception as e:  # noqa: BLE001
            rec(f"stops when {label}", False, f"{type(e).__name__}: {e}"[:300])

    print("== 5. rule switch: --no_support disables R2 and leaves R1 intact (real package)")
    import brickexp.brick_reject as br
    import brickexp.brick_reject_ablate as bra

    occ = {(5, 5, 0)}
    table = [
        ("R2 on, hovering brick -> unsupported", br.local_check("1x1 (0,0,1)", occ, True)[0], "unsupported"),
        ("R2 on, brick on floor -> ok", br.local_check("1x1 (5,5,0)", occ, True)[0], "collision"),
        ("R2 on accepts supported", br.local_check("1x1 (5,5,1)", occ, True)[0], None),
        ("R2 off (patch asked for support)", bra._patched("1x1 (0,0,1)", occ, True)[0], None),
        ("R2 off (no support)", bra._patched("1x1 (0,0,1)", occ, False)[0], None),
        ("R2 off still enforces dims", bra._patched("3x3 (0,0,0)", occ)[0], "dims"),
        ("R2 off still enforces collision", bra._patched("1x1 (5,5,0)", occ)[0], "collision"),
        ("R2 off still enforces bounds", bra._patched("1x1 (20,5,0)", occ)[0], "out_of_bounds"),
        ("R2 off still enforces format", bra._patched("nope", occ)[0], "format"),
        ("R2 off permits z=0 on nothing", bra._patched("2x4 (0,0,0)", set())[0], None),
    ]
    for name, got, want in table:
        rec(name, got == want, f"got={got!r} want={want!r}")

    print("== 6. the wrapper forwards argv untouched except the switch")
    captured = {}
    orig = br.main
    try:
        br.main = lambda: captured.update(argv=list(sys.argv), patched=br.local_check is bra._patched)
        argv = ["-m", "--model", "M", "--arm", "budget", "--budget", "50", "--eval_jsonl", "E",
                "--out_dir", "O", "--tag", "T", "--seed", "0", "--limit", "5"]
        sys.argv = list(argv) + ["--no_support"]
        bra.main()
        rec("--no_support removed before argparse", "--no_support" not in captured["argv"], captured["argv"])
        rec("--no_support patched local_check", captured["patched"] is True)
        rec("all other args preserved", captured["argv"][1:] == argv[1:], captured["argv"][1:])
        br.local_check = bra._ORIG_LOCAL_CHECK
        sys.argv = list(argv) + ["--with_support"]
        bra.main()
        rec("--with_support is a no-op", captured["patched"] is False)
        sys.argv = list(argv) + ["--no_support", "--with_support"]
        _expect_die(bra.main, "rejects both switches at once")
    finally:
        br.main = orig
        br.local_check = bra._ORIG_LOCAL_CHECK

    print("== 7. module entry point and CLI surface")
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               PYTHONPATH=str(ROOT / "dist" / "kaggle_ablation" / "_replay_repo"))
    replay = ROOT / "dist" / "kaggle_ablation" / "_replay_repo"
    if not (replay / "brickexp").is_dir():
        shutil.copytree(ROOT / "brickexp", replay / "brickexp",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.bak.py"))
        shutil.copytree(ROOT / "vendor" / "BrickGPT" / "src", replay / "vendor" / "BrickGPT" / "src")
    r = subprocess.run([sys.executable, "-m", "brickexp.brick_reject_ablate", "--help"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=str(replay), env=env)
    flags = ["--model", "--arm", "--eval_jsonl", "--out_dir", "--tag", "--limit", "--seed",
             "--temperature", "--budget"]
    missing = [f for f in flags if f not in (r.stdout or "")]
    rec("`python -m brickexp.brick_reject_ablate --help` works", r.returncode == 0,
        (r.stderr or "")[-300:])
    rec("all forwarded flags exist in the CLI", not missing, missing)
    rec("--no_support is not a real argparse flag (wrapper-only)",
        "--no_support" not in (r.stdout or ""))

    print("== 8. frozen matrix and tag scheme")
    plan_smoke = [(ck, 0, c) for ck in K.CKPT_SNAP for c in K.CONDS]
    plan_full = [(ck, sd, c) for sd in (0, 1, 2) for ck in K.CKPT_SNAP for c in K.CONDS]
    rec("smoke plan = 6 runs x 5 prompts = 30 outputs", len(plan_smoke) * 5 == 30, len(plan_smoke))
    rec("full plan = 18 runs x 30 prompts = 540 outputs", len(plan_full) * K.N_PROMPTS == 540,
        len(plan_full) * K.N_PROMPTS)
    rec("conditions are exactly B0/B50_sup/B50_nosup", K.CONDS == ["B0", "B50_sup", "B50_nosup"], K.CONDS)
    rec("global budget is the frozen 50", K.cfg_for("all")["budget"] == 50)
    rx = re.compile(r"^eval_ruleab_(ep[0-9]+)_(B[0-9]+(?:_sup|_nosup)?)_s([0-9]+)$")
    tags = ["ruleab_%s_%s_s%d" % (ck, c, sd) for ck, sd, c in plan_full]
    miss = [t for t in tags if not rx.match("eval_" + t)]
    rec("every full tag matches analyze_ablation.py's regex", not miss, miss[:4])
    rec("smoke files are invisible to the analysis regex",
        all(not rx.match("eval_" + "smoke_%s_%s_s0" % (ck, c)) for ck in K.CKPT_SNAP for c in K.CONDS))
    rec("checkpoint -> snapshot mapping is the real directory names",
        K.CKPT_SNAP == {"ep1": "snap_237", "ep5": "snap_1185"}, K.CKPT_SNAP)

    print("== 8b. batch kernels (each batch must finish one more balanced design)")
    audit = json.loads((RES / "matrix_audit.json").read_text(encoding="utf-8")) \
        if (RES / "matrix_audit.json").is_file() else {}
    batches = K.load_batches() if audit else {}
    rec("matrix audit exists and is consistent",
        bool(audit) and audit.get("missing_outputs") == 30 * sum(len(v) for v in batches.values()),
        f"missing={audit.get('missing_outputs')} batches={ {k: len(v) for k, v in batches.items()} }")
    seen = []
    for name, runs in batches.items():
        cks = {r[0] for r in runs}
        conds = {r[1] for r in runs}
        sds = {r[2] for r in runs}
        rec(f"batch {name}: single seed, valid checkpoints/conditions",
            len(sds) == 1 and cks <= set(K.CKPT_SNAP) and conds <= set(K.CONDS),
            f"seeds={sds} ckpts={cks} conds={conds}")
        try:
            code_b = K.render_kernel(name)
            rec(f"batch {name}: kernel source compiles", True, f"{len(code_b)} bytes")
        except SystemExit as e:
            rec(f"batch {name}: kernel source compiles", False, str(e)[:300])
        cfg_b = K.cfg_for(name)
        rec(f"batch {name}: config carries exactly its runs",
            cfg_b["runs"] == [[ck, int(sd.lstrip("s")), cond] for ck, cond, sd in runs],
            cfg_b["runs"])
        seen += [f"{ck}/{cond}/{sd}" for ck, cond, sd in runs]
    missing_cells = {f"{r.split('/')[0]}/{r.split('/')[1]}/{r.split('/')[2]}"
                     for v in (audit.get("batches") or {}).values() for r in v}
    rec("batches partition the missing runs with no overlap and no gap",
        len(seen) == len(set(seen)) and set(seen) == missing_cells,
        f"{len(seen)} listed vs {len(missing_cells)} missing")
    full = K.cfg_for("all")
    rec("the full config still describes 18 runs x 30 prompts",
        len(full["runs"]) == 18 and full["n_prompts"] == 30, len(full["runs"]))
    rec("every batch run tag matches the analysis regex",
        all(rx.match("eval_" + "ruleab_%s_%s_s%d" % (ck, cond, int(sd.lstrip("s"))))
            for runs in batches.values() for ck, cond, sd in runs))
    src_b = K.KERNEL_TEMPLATE
    rec("kernel no longer runs a smoke stage or the removed plan helper",
        "plan_for" not in src_b and 'execute("smoke"' not in src_b, "batch-only kernel")
    # the run-label formatter is the one piece of the run loop that is pure and testable offline;
    # a tuple-order slip here cost a whole kernel launch on 2026-11-30, so it is asserted directly.
    try:
        ns_b = _run_kernel_module(K.render_kernel("s1"), scratch / "in_none", scratch / "out", scratch / "tmp_b")
        rec("kernel fmt_run labels a run correctly",
            ns_b["fmt_run"]("ep1", 1, "B50_nosup") == "ep1/B50_nosup/s1",
            ns_b["fmt_run"]("ep1", 1, "B50_nosup"))
        rec("kernel tag_for matches the analysis regex",
            bool(rx.match("eval_" + ns_b["tag_for"]("ep5", 2, "B50_sup"))),
            ns_b["tag_for"]("ep5", 2, "B50_sup"))
        rec("every batch run formats without a type error",
            all(ns_b["fmt_run"](ck, int(sd.lstrip("s")), cond)
                for runs in batches.values() for ck, cond, sd in runs))
    except Exception as e:  # noqa: BLE001
        rec("kernel fmt_run labels a run correctly", False, f"{type(e).__name__}: {e}"[:300])

    print("== 9. analysis / Gurobi / CLIP entry points import cleanly")
    for mod in ("analyze_ablation", "gurobi_ablation", "render_clip"):
        p = RES / f"{mod}.py"
        try:
            ast.parse(p.read_text(encoding="utf-8"))
            rec(f"{mod}.py parses", True)
        except SyntaxError as e:
            rec(f"{mod}.py parses", False, repr(e))

    print("== 10. the offline metrics can actually run on this machine")
    ns = {}
    src = (ROOT / "results/v2/recog/build.py").read_text(encoding="utf-8")
    exec(re.search(r"CAT = \{.*?\}", src, re.S).group(0), ns)
    cat = ns["CAT"]
    cat_rows = [json.loads(l) for l in (ROOT / K.EVAL_JSONL).read_text(encoding="utf-8").splitlines() if l.strip()]
    rec("every dev30 category_id has a label", all(r["category_id"] in cat for r in cat_rows),
        [r["category_id"] for r in cat_rows if r["category_id"] not in cat][:3])
    rec("dev30 covers all 21 classes", len({cat[r["category_id"]] for r in cat_rows}) == 21,
        len({cat[r["category_id"]] for r in cat_rows}))
    try:
        from brickexp.checker import gurobi_available
        rec("Gurobi licence works (needed for the physics metric)", gurobi_available() is True)
    except Exception as e:  # noqa: BLE001
        rec("Gurobi licence works (needed for the physics metric)", False, f"{type(e).__name__}: {e}")
    # renderer + frozen CLIP, on one real frozen output, with the network switched off
    os.environ["HF_HUB_OFFLINE"] = "1"
    struct = None
    for f in sorted((ROOT / "results/v3").glob("eval_m1_snap_1185_B10_s0.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                struct = json.loads(ln)
                break
    tmp_img = scratch / "one.png"
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        from render4 import render4
        st = render4(struct["attempts"][0]["raw"] if struct else "", tmp_img)
        rec("frozen renderer produces a 1024 px image",
            tmp_img.is_file() and tmp_img.stat().st_size > 5000 and st.get("drawn", 0) > 0,
            {k: st[k] for k in ("renderable", "drawn", "n_patterns") if k in st})
        import open_clip  # noqa: F401
        m, _, _ = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
        rec("frozen OpenCLIP weights load from cache (no download)", True,
            f"{sum(x.numel() for x in m.parameters()) / 1e6:.0f} M params")
    except Exception as e:  # noqa: BLE001
        rec("frozen renderer + OpenCLIP load", False, f"{type(e).__name__}: {e}"[:300])

    shutil.rmtree(scratch, ignore_errors=True)
    return _finish(t0)


def _finish(t0: float, aborted: bool = False) -> int:
    bad = [r for r in RESULTS if not r["ok"]]
    payload = {"when": time.strftime("%Y-%m-%d %H:%M:%S"), "elapsed_s": round(time.time() - t0, 1),
               "n_checks": len(RESULTS), "n_failed": len(bad), "aborted": aborted,
               "checks": RESULTS}
    out = RES / "preflight.json"
    out.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"\n{len(RESULTS) - len(bad)}/{len(RESULTS)} checks passed -> {out}")
    if bad:
        print("FAILED:")
        for b in bad:
            print(" -", b["check"], "::", b["detail"])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run())
