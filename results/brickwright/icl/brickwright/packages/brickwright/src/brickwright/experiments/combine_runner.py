"""Background 0-shot/2-shot workers with resumable receipts and full requests."""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from brickwright.config import Config, Effort
from brickwright.driver import loop
from brickwright.driver.completion import litellm_complete
from brickwright.record import Record

from .combine_archive import Archive, audit, dump
from .combine_data import OUTPUT, ROOT, task_prompt
from .combine_runtime import CombineRuntime

CONCURRENCY = 5


def audited_completion(record, runtime, archive):
    complete = litellm_complete()

    def call(**kwargs):
        folder = archive.request(kwargs, record.source_sha256)
        start = time.perf_counter()
        try:
            response = complete(**kwargs)
        except Exception as exc:
            dump(
                folder / "error.json",
                {
                    "type": type(exc).__name__,
                    "message": str(exc),
                    "elapsed": time.perf_counter() - start,
                },
            )
            raise
        dump(folder / "response.json", response.model_dump())
        runtime.pending_call_ids = [
            t.id for t in response.choices[0].message.tool_calls or []
        ]
        dump(
            folder / "usage.json",
            {
                "elapsed": time.perf_counter() - start,
                "usage": response.usage.model_dump() if response.usage else None,
                "estimated_cost_usd": response._hidden_params.get("response_cost"),
                "response_model": response.model,
            },
        )
        if runtime.rendered == record.source_sha256:
            # A successful model response after a request containing the current
            # render proves the image was supplied before a later finalize call.
            current_images = {
                a["sha256"]
                for a in archive.assets
                if a.get("kind") == "render"
                and a.get("source_sha256") == record.source_sha256
            }
            request_images = {
                a["sha256"]
                for a in archive.assets
                if a.get("request") == archive.requests
            }
            if current_images & request_images:
                runtime.seen = record.source_sha256
        archive.event(
            "completion",
            request=archive.requests,
            elapsed=time.perf_counter() - start,
            source_sha256=record.source_sha256,
        )
        return response

    return call


def worker(pair_id: str, condition: str, slot: Path):
    slot.mkdir(parents=True, exist_ok=False)
    spec = json.loads(
        (OUTPUT / "pairs" / pair_id / "pair.json").read_text(encoding="utf-8")
    )
    examples = [
        {
            "task": task,
            "prompt": (OUTPUT / "examples" / task / "prompt.txt").read_text(
                encoding="utf-8"
            ),
            "code": (OUTPUT / "examples" / task / "build.py").read_text(
                encoding="utf-8"
            ),
        }
        for task in spec["source_ids"]
    ]
    prompt = task_prompt(spec, condition)
    config = Config(
        model="deepseek-v4-flash",
        effort=Effort.NONE,
        max_turns=100,
        max_validations=50,
        max_cost=2,
        request_timeout=240,
        build_timeout=120,
        render_timeout=300,
        records_dir=slot / "records",
        subagents_enabled=False,
    )
    record = Record.create(config, prompt=prompt)
    archive = Archive(record.path)
    runtime = CombineRuntime(examples, condition, archive)
    dump(
        record.path / "experiment.json",
        {
            "pair": spec,
            "condition": condition,
            "examples": examples,
            "config": config.model_dump(),
            "dataset_root": str(OUTPUT),
        },
    )
    dump(
        slot / "running.json",
        {"pid": os.getpid(), "record": str(record.path), "started": time.time()},
    )
    error = None
    try:
        with patch.object(
            loop,
            "litellm_complete",
            lambda: audited_completion(record, runtime, archive),
        ):
            result = loop.run_agent(record, config, runtime=runtime)
        dump(record.path / "result.json", result.model_dump())
    except Exception:  # noqa: BLE001 -- persist failed experiments before returning
        error = traceback.format_exc()
        dump(record.path / "exception.json", {"traceback": error})
    meta = record.read_meta()
    integrity = audit(record.path)
    accepted = (
        meta.finalized
        and meta.exported_source_sha256
        == runtime.seen
        == runtime.validated
        == record.source_sha256
    )
    receipt = {
        "pair_id": pair_id,
        "condition": condition,
        "max_turns": config.max_turns,
        "record": str(record.path),
        "finalized": meta.finalized,
        "accepted": accepted,
        "archive": integrity,
        "error": error,
        "stop_reason": meta.stop_reason,
        "turns": meta.turns,
        "validations": meta.validations,
        "usage": meta.usage.model_dump() if meta.usage else None,
        "timing": meta.timing.model_dump() if meta.timing else None,
        "semantic_review": "not_reviewed",
    }
    dump(slot / "receipt.json", receipt)
    return receipt


def receipts():
    return [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted((OUTPUT / "runs").glob("pair-*/*/attempt-*/receipt.json"))
    ]


def progress():
    rows = receipts()
    for row in rows:
        if "max_turns" not in row:
            meta = json.loads(
                (Path(row["record"]) / "meta.json").read_text(encoding="utf-8")
            )
            row["max_turns"] = meta["generation"]["config"]["max_turns"]
    latest = {(r["pair_id"], r["condition"]): r for r in rows}
    summary = {
        "completed": len(latest),
        "total": 40,
        "accepted": sum(r["accepted"] for r in latest.values()),
        "known_cost_usd": sum(
            (r.get("usage") or {}).get("known_cost_usd", 0) or 0 for r in rows
        ),
        "conditions": {
            c: {
                "denominator": 20,
                "completed": sum(r["condition"] == c for r in latest.values()),
                "accepted": sum(
                    r["condition"] == c and r["accepted"] for r in latest.values()
                ),
            }
            for c in ["0shot", "2shot"]
        },
        "results": list(latest.values()),
    }
    dump(OUTPUT / "progress.json", summary)
    fields = [
        "pair_id",
        "condition",
        "max_turns",
        "accepted",
        "stop_reason",
        "turns",
        "validations",
        "elapsed_seconds",
        "cost_usd",
        "record",
    ]
    with (OUTPUT / "results.csv").open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for r in latest.values():
            writer.writerow(
                {
                    **{k: r[k] for k in fields if k in r},
                    "elapsed_seconds": (r.get("timing") or {}).get("total"),
                    "cost_usd": (r.get("usage") or {}).get("cost_usd"),
                }
            )
    text = "# DeepSeek Model ICL-combine results\n\n"
    text += f"Completed {summary['completed']}/40; accepted {summary['accepted']}; known estimated cost ${summary['known_cost_usd']:.4f}.\n\n"
    text += "| Condition | Completed / 20 | Accepted / 20 |\n| --- | ---: | ---: |\n"
    for c, r in summary["conditions"].items():
        text += f"| {c} | {r['completed']} | {r['accepted']} |\n"
    text += "\nAccepted means finalized, physically validated, <=400 parts, and a render of the final source sent to the model. It does not establish semantic fidelity. Semantic review is pending. Failed tasks remain in the denominator. See results.csv, progress.json, runs/*/*/attempt-*/receipt.json.\n"
    text += "\nInitial pair-001 workers started with a 200-turn limit. Subsequent workers use 100 turns. Per-run limits are recorded in results.csv; comparisons must account for this protocol change.\n"
    (OUTPUT / "RESULTS.md").write_text(text, encoding="utf-8")
    return summary


def infrastructure_failure(receipt):
    if (
        receipt.get("accepted")
        or receipt.get("finalized")
        or receipt.get("stop_reason") in {"max_turns", "finalized"}
    ):
        return False
    if receipt.get("stop_reason") == "infrastructure_failure":
        return True
    error = receipt.get("error") or ""
    return any(
        marker in error
        for marker in [
            "MemoryError",
            "[WinError 1450]",
            "OpenBLAS error: Memory allocation",
        ]
    )


def launch_job(job, *, retry_infrastructure=False):
    pair_id, condition = job
    folder = OUTPUT / "runs" / pair_id / condition
    folder.mkdir(parents=True, exist_ok=True)
    previous = sorted(p for p in folder.glob("attempt-*") if p.is_dir())
    if retry_infrastructure:
        latest = previous[-1] / "receipt.json" if previous else None
        if (
            latest is None
            or not latest.exists()
            or not infrastructure_failure(
                json.loads(latest.read_text(encoding="utf-8"))
            )
        ):
            return
    elif any((p / "receipt.json").exists() for p in previous):
        return
    # A recovered driver may encounter workers inherited from its predecessor.
    # Wait for their receipt instead of launching duplicate paid experiments.
    from .combine_dashboard import process_alive

    for attempt in previous:
        if (attempt / "receipt.json").exists():
            continue
        running_file = attempt / "running.json"
        if running_file.exists():
            running = json.loads(running_file.read_text(encoding="utf-8"))
            while process_alive(running.get("pid")):
                time.sleep(1)
            if (attempt / "receipt.json").exists():
                return
    # Prior artifacts are never overwritten. Only explicitly requested
    # infrastructure failures may be retried; model outcomes are not resampled.
    slot = folder / f"attempt-{len(previous) + 1:02d}"
    with (folder / f"{slot.name}.log").open("wb") as log:
        subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                "-m",
                "brickwright.experiments.combine_runner",
                "worker",
                "--pair",
                pair_id,
                "--condition",
                condition,
                "--slot",
                str(slot),
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=False,
            cwd=ROOT / "brickwright",
            env={
                **os.environ,
                "OPENBLAS_NUM_THREADS": "1",
                "OMP_NUM_THREADS": "1",
                "MKL_NUM_THREADS": "1",
                "NUMEXPR_NUM_THREADS": "1",
            },
        )


def remaining_job_phases():
    return [
        [(f"pair-{i:03d}", condition) for i in range(2, 21)]
        for condition in ["2shot", "0shot"]
    ]


def batch():
    checks = json.loads((OUTPUT / "example_validation.json").read_text())
    assert len(checks) == 40 and all(c["ok"] for c in checks)
    # Dedicated driver lock prevents two recovery launches from duplicating jobs.
    import msvcrt

    with (OUTPUT / "batch.lock").open("a+b") as lock:
        lock.write(b"0")
        lock.flush()
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        dump(
            OUTPUT / "batch.json",
            {
                "pid": os.getpid(),
                "started": time.time(),
                "status": "pilot",
                "concurrency": CONCURRENCY,
            },
        )
        for condition in ["0shot", "2shot"]:
            launch_job(("pair-001", condition))
            state = progress()
            pilot = next(
                (
                    r
                    for r in state["results"]
                    if r["pair_id"] == "pair-001" and r["condition"] == condition
                ),
                None,
            )
            if pilot is None or pilot["error"] or not pilot["archive"]["complete"]:
                dump(
                    OUTPUT / "batch.json",
                    {
                        "pid": os.getpid(),
                        "status": "pilot_infrastructure_failed",
                        "receipt": pilot,
                    },
                )
                return
        dump(
            OUTPUT / "pilot_passed.json",
            {
                "archive_and_runtime": True,
                "note": "Model failures remain outcomes; not selected by generation success.",
            },
        )
        dump(
            OUTPUT / "batch.json",
            {"pid": os.getpid(), "status": "running", "concurrency": CONCURRENCY},
        )
        for jobs in remaining_job_phases():
            dump(
                OUTPUT / "batch.json",
                {
                    "pid": os.getpid(),
                    "status": "running",
                    "concurrency": CONCURRENCY,
                    "condition": jobs[0][1],
                    "new_worker_max_turns": 100,
                },
            )
            with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
                for _ in pool.map(launch_job, jobs):
                    state = progress()
                    print(
                        f"Completed {state['completed']}/40; accepted {state['accepted']}",
                        flush=True,
                    )
        state = progress()
        dump(
            OUTPUT / "batch.json",
            {
                "status": "completed",
                "completed": state["completed"],
                "finished": time.time(),
            },
        )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["worker", "batch", "status"])
    parser.add_argument("--pair")
    parser.add_argument("--condition", choices=["0shot", "2shot"])
    parser.add_argument("--slot", type=Path)
    args = parser.parse_args()
    if args.mode == "worker":
        worker(args.pair, args.condition, args.slot)
    elif args.mode == "batch":
        batch()
    else:
        print(json.dumps(progress(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
