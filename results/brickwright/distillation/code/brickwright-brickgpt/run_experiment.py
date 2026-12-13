"""Independent, restartable BrickGPT experiment; default stage is the 10-item pilot."""

import argparse
import contextlib
import csv
import json
import os
import statistics
import subprocess
import sys
import time
import traceback
from pathlib import Path
from unittest.mock import patch

# Set before importing Brickwright/NumPy, including in spawned build processes.
# Independent jobs wait on the API; a BLAS thread pool per job wastes commit.
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1",
                  MKL_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for package in ("brickwright", "bricklayer"):
    source = HERE / "source/packages" / package / "src"
    if source.exists():
        sys.path.insert(0, str(source))

from archive import Archive, digest, dump
from brickwright.config import Config, Effort
from brickwright.driver import loop
from brickwright.driver.completion import litellm_complete
from brickwright.record import Record


def make_config(records):
    return Config(model="deepseek-v4-flash", effort=Effort.NONE, max_turns=30,
                  max_validations=50, max_cost=5, request_timeout=240,
                  build_timeout=120, render_timeout=300, records_dir=records,
                  subagents_enabled=False)


@contextlib.contextmanager
def file_lock(path, blocking=True):
    import msvcrt

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as file:
        if path.stat().st_size == 0:
            file.write(b"0")
            file.flush()
        while True:
            try:
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if not blocking:
                    raise RuntimeError(f"Another supervisor holds {path}") from None
                time.sleep(0.25)
        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)


class ArchivedRuntime(loop.AgentRuntime):
    """Original tools and feedback, with the user-approved stopping guidance."""

    def system_message(self, config):
        message = super().system_message(config)
        message["content"] += "\n\nOnce the result matches the description, finalize it. Do not repeatedly refine minor details."
        return message

    def __init__(self, archive):
        self.archive = archive
        self.pending_calls = []

    def execute_tool(self, record, config, name, arguments):
        before = self.archive.inventory(record)
        call_id = None
        for i, call in enumerate(self.pending_calls):
            if call["name"] == name and call["arguments"] == arguments:
                call_id = call["id"]
                del self.pending_calls[:i + 1]
                break
        try:
            if name in {"render", "finalize"}:
                # Same lock used by the concurrent ICL-combine experiment.
                with file_lock(ROOT / "output/icl-combine-model/render.lock"):
                    outcome = super().execute_tool(record, config, name, arguments)
            else:
                outcome = super().execute_tool(record, config, name, arguments)
        except BaseException:
            self.archive.event("tool_exception", tool_call_id=call_id, name=name)
            raise
        self.archive.tool(record, name, arguments, outcome, call_id, before)
        return outcome


def archived_completion(record, runtime, archive, complete=None):
    complete = complete or litellm_complete()

    def call(**kwargs):
        folder = archive.request(kwargs, record.source_sha256)
        start = time.perf_counter()
        try:
            response = complete(**kwargs)
        except BaseException:
            dump(folder / "error.json", {"traceback": traceback.format_exc(),
                                         "elapsed": time.perf_counter() - start})
            raise
        dump(folder / "response.json", response.model_dump())
        runtime.pending_calls = [{"id": tc.id, "name": tc.function.name,
                                  "arguments": loop.tool_call_arguments(tc)}
                                 for tc in response.choices[0].message.tool_calls or []]
        dump(folder / "usage.json", {"elapsed": time.perf_counter() - start,
                                     "usage": response.usage.model_dump() if response.usage else None,
                                     "response_model": response.model,
                                     "estimated_cost_usd": response._hidden_params.get("response_cost")})
        archive.event("response", turn=archive.requests, elapsed=time.perf_counter() - start)
        return response

    return call


def samples():
    data = json.loads((HERE / "dataset.json").read_text(encoding="utf-8"))
    raw = (HERE / "manifest.jsonl").read_bytes()
    if digest(raw) != data["manifest_sha256"]:
        raise RuntimeError("Manifest hash changed")
    return [json.loads(line) for line in raw.decode("utf-8").splitlines()]


def worker(sample_id, slot):
    # The supervisor may have died while this worker remained alive. Only one
    # attempt may make model calls for a sample, even across supervisor restarts.
    with file_lock(slot.parent / "sample.lock"):
        previous = read_receipts().get(sample_id)
        if previous:
            return previous
        return run_worker(sample_id, slot)


def run_worker(sample_id, slot):
    slot.mkdir(parents=True, exist_ok=False)
    spec = next(row for row in samples() if row["sample_id"] == sample_id)
    record = None
    archive = None
    started = time.time()
    error = None
    try:
        config = make_config(slot / "records")
        record = Record.create(config, prompt=spec["prompt"])
        archive = Archive(record.path)
        runtime = ArchivedRuntime(archive)
        dump(record.path / "experiment.json", {"sample": spec, "config": config.model_dump(),
                                               "source_snapshot": "source_snapshot.json"})
        dump(slot / "running.json", {"pid": os.getpid(), "record": str(record.path), "started": started})
        wrapped = archived_completion(record, runtime, archive)
        with patch.object(loop, "litellm_complete", lambda: wrapped):
            report = loop.run_agent(record, config, runtime=runtime)
        dump(record.path / "result.json", report.model_dump())
    except BaseException:  # noqa: BLE001 -- persist an interrupted worker before exiting
        error = traceback.format_exc()
        dump(slot / "exception.json", {"traceback": error})
    meta = record.read_meta().model_dump(mode="json") if record else {}
    try:
        integrity = archive.audit() if archive else {"complete": False}
    except Exception:  # noqa: BLE001 -- a failed audit must also produce a receipt
        integrity = {"complete": False, "error": traceback.format_exc()}
    receipt = {"sample_id": sample_id, "category_id": spec["category_id"],
               "prompt": spec["prompt"], "object_id": spec["object_id"],
               "record": str(record.path) if record else None,
               "started": started, "finished": time.time(), "elapsed": time.time() - started,
               "finalized": meta.get("finalized", False), "turns": meta.get("turns", 0),
               "max_turns": 30, "stop_reason": meta.get("stop_reason", "error"),
               "usage": meta.get("usage"), "timing": meta.get("timing"),
               "validations": meta.get("validations", 0), "validation_failures": meta.get("validation_failures"),
               "archive": integrity, "error": error, "semantic_review": "not_reviewed"}
    dump(slot / "receipt.json", receipt)
    return receipt


def read_receipts(include_startup_failures=False):
    result = {}
    for path in sorted((HERE / "runs").glob("*/attempt-*/receipt.json")):
        row = json.loads(path.read_text(encoding="utf-8"))
        result[row["sample_id"]] = row
    if not include_startup_failures:
        for sample_id, row in list(result.items()):
            base = HERE / "runs" / sample_id
            if (not row.get("finalized") and not row.get("turns")
                    and row.get("stop_reason") in {None, "error", "worker_crash"}
                    and not any(base.glob("attempt-*/records/*/requests/*/request.json"))):
                del result[sample_id]
    return result


def commit_available():
    """Windows committed-memory headroom, including pagefile backing."""
    import ctypes
    from ctypes import wintypes

    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
            (name, ctypes.c_ulonglong) for name in (
                "total_phys", "available_phys", "total_page", "available_page",
                "total_virtual", "available_virtual", "available_extended")]

    status = MemoryStatus()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("Cannot inspect Windows committed memory before launching workers")
    return status.available_page


def process_running(pid):
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        return ctypes.get_last_error() == 5  # Unknown/access-denied must not start duplicate work.
    try:
        code = wintypes.DWORD()
        return not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value == 259
    finally:
        kernel.CloseHandle(handle)


class RecoveredProcess:
    def __init__(self, pid):
        self.pid = pid

    def poll(self):
        return None if process_running(self.pid) else 0


def running_attempt(base):
    for file in sorted(base.glob("attempt-*/running.json"), reverse=True):
        if (file.parent / "receipt.json").exists():
            continue
        state = json.loads(file.read_text(encoding="utf-8"))
        if process_running(state["pid"]):
            return file.parent, RecoveredProcess(state["pid"])
    return None


def progress(selected, running=None, stage="pilot", state="running"):
    receipts = read_receipts()
    rows = [receipts[row["sample_id"]] for row in selected if row["sample_id"] in receipts]
    turns = [r["turns"] for r in rows]
    summary = {"stage": stage, "state": state, "updated": time.time(),
               "completed": len(rows), "total": len(selected), "planned_total": 2000,
               "finalized": sum(r["finalized"] for r in rows),
               "at_turn_limit": sum(r["stop_reason"] == "max_turns" for r in rows),
               "median_turns": statistics.median(turns) if turns else None,
               "max_observed_turns": max(turns) if turns else None,
               "known_cost_usd": sum((r.get("usage") or {}).get("known_cost_usd", 0) or 0 for r in rows),
               "running": running or [], "results": rows}
    summary["startup_failures_preserved"] = len(read_receipts(True)) - len(receipts)
    summary["concurrency_limit"] = 50
    summary["commit_available_gib"] = round(commit_available() / 2**30, 2)
    dump(HERE / "progress.json", summary)
    fields = ["sample_id", "category_id", "prompt", "finalized", "turns", "stop_reason",
              "validations", "elapsed", "cost_usd", "archive_complete", "record"]
    temporary = HERE / "results.csv.tmp"
    with temporary.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({**row, "cost_usd": (row.get("usage") or {}).get("cost_usd"),
                             "archive_complete": row["archive"]["complete"]})
    temporary.replace(HERE / "results.csv")
    review(selected, receipts, summary)
    return summary


def review(selected, receipts, summary):
    from review_page import render_review

    render_review(HERE, selected, receipts, summary)


def preflight():
    from brickwright.driver.messages import system_message
    from brickwright.tools import render_available

    assert os.environ.get("DS_API"), "DS_API is missing"
    assert render_available(), "LDraw library is unavailable"
    index = json.loads((HERE / "source_snapshot.json").read_text(encoding="utf-8"))
    assert all(digest((HERE / "source" / name).read_bytes()) == sha for name, sha in index["files"].items())
    import bricklayer

    import brickwright

    assert Path(brickwright.__file__).is_relative_to(HERE / "source")
    assert Path(bricklayer.__file__).is_relative_to(HERE / "source")
    config = make_config(HERE / "runs")
    original = loop.AgentRuntime()
    text = original.system_message(config)
    assert text == system_message(config)
    text = ArchivedRuntime(Archive(HERE / "prompt_audit")).system_message(config)
    dump(HERE / "system_message.json", text)
    dump(HERE / "tools.json", original.available_tools(config))
    rows = samples()
    assert len(rows) == len({r["object_id"] for r in rows}) == 2000
    assert all(r["prompt"] == r["captions"][0] for r in rows)
    dump(HERE / "preflight.json", {"passed": True, "time": time.time(),
                                   "python": sys.executable, "source": str(brickwright.__file__),
                                   "system_sha256": digest(text["content"].encode()),
                                   "config": config.model_dump()})


def batch(stage):
    with file_lock(HERE / "supervisor.lock", blocking=False):
        preflight()
        selected = samples()[:10] if stage == "pilot" else samples()
        done = read_receipts()
        queue = []
        running = []
        for spec in selected:
            if spec["sample_id"] in done:
                continue
            previous = running_attempt(HERE / "runs" / spec["sample_id"])
            if previous:
                running.append((spec, *previous))
            else:
                queue.append(spec)
        while queue or running:
            draining = (HERE / "STOP_AFTER_RUNNING").exists()
            if draining:
                queue.clear()
            while queue and len(running) < 50:
                if (HERE / "STOP_AFTER_RUNNING").exists():
                    queue.clear()
                    break
                # Leave room for tool subprocesses. After existing heavyweight
                # workers finish, the replacement single-thread workers fill 50 slots.
                if commit_available() < 2 * 2**30:
                    break
                spec = queue.pop(0)
                base = HERE / "runs" / spec["sample_id"]
                # An interrupted prior attempt is retained, never overwritten.
                n = len([p for p in base.glob("attempt-*") if p.is_dir()]) + 1
                slot = base / f"attempt-{n:03d}"
                base.mkdir(parents=True, exist_ok=True)
                stdout = (base / f"attempt-{n:03d}.stdout.log").open("ab")
                stderr = (base / f"attempt-{n:03d}.stderr.log").open("ab")
                try:
                    child = subprocess.Popen([sys.executable, "-X", "utf8", str(Path(__file__)),
                                              "worker", spec["sample_id"], str(slot)],
                                             cwd=HERE, stdout=stdout, stderr=stderr,
                                             creationflags=subprocess.CREATE_NO_WINDOW)
                finally:
                    stdout.close()
                    stderr.close()
                running.append((spec, slot, child))
                time.sleep(0.5)
            active = []
            for spec, slot, child in running:
                code = child.poll()
                if code is None:
                    active.append((spec, slot, child))
                elif not (slot / "receipt.json").exists() and spec["sample_id"] not in read_receipts():
                    dump(slot / "receipt.json", {"sample_id": spec["sample_id"],
                         "category_id": spec["category_id"], "prompt": spec["prompt"],
                         "finalized": False, "turns": 0, "stop_reason": "worker_crash",
                         "validations": 0, "elapsed": None, "record": None, "usage": None,
                         "archive": {"complete": False}, "error": f"worker exit code {code}"})
            running = active
            state = "awaiting_pilot_review" if stage == "pilot" else "complete"
            if draining:
                state = "stopped_after_running"
            progress(selected, [{"sample_id": s["sample_id"], "pid": p.pid, "slot": str(slot)}
                                for s, slot, p in running], stage, ("draining" if draining else "running") if running or queue else state)
            if running or queue:
                time.sleep(5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("start", "batch", "progress"):
        sub.add_parser(name).add_argument("--stage", choices=["pilot", "full"], default="pilot")
    sub.add_parser("preflight")
    sub.add_parser("smoke")
    worker_parser = sub.add_parser("worker")
    worker_parser.add_argument("sample_id")
    worker_parser.add_argument("slot", type=Path)
    args = parser.parse_args()
    os.environ.update(PYTHONUTF8="1", LITELLM_LOCAL_MODEL_COST_MAP="True",
                      LDRAW_LIBRARY_PATH=str(ROOT / "brickwright/ldraw-library"),
                      TEMP=str(ROOT / "temp"), TMP=str(ROOT / "temp"))
    if args.command == "start":
        with (HERE / "supervisor.stdout.log").open("ab") as stdout, (HERE / "supervisor.stderr.log").open("ab") as stderr:
            child = subprocess.Popen([sys.executable, "-X", "utf8", str(Path(__file__)),
                                      "batch", "--stage", args.stage], cwd=HERE,
                                     stdout=stdout, stderr=stderr,
                                     creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
        launch = {"supervisor_pid": child.pid, "stage": args.stage, "started": time.time()}
        dump(HERE / "launch.json", launch)
        print(json.dumps(launch))
    elif args.command == "worker":
        worker(args.sample_id, args.slot)
    elif args.command == "batch":
        batch(args.stage)
    elif args.command == "smoke":
        preflight()
        config = make_config(ROOT / "temp/brickgpt-render-smoke")
        record = Record.create(config, prompt="Rendering smoke check; no API call")
        archive = Archive(record.path)
        runtime = ArchivedRuntime(archive)
        for name in ("render", "finalize"):
            outcome = runtime.execute_tool(record, config, name, {})
            assert outcome.ok, outcome.content
        from PIL import Image

        with Image.open(record.render_path) as image:
            assert image.width >= 512 and image.height >= 512
            size = image.size
        dump(HERE / "render_smoke.json", {"passed": True, "record": str(record.path),
                                          "image": str(record.render_path), "size": size})
        print(json.dumps({"passed": True, "record": str(record.path), "size": size}))
    elif args.command == "preflight":
        preflight()
        print("Preflight passed")
    else:
        # Read-only: do not race supervisor writes or change its state.
        saved = json.loads((HERE / "progress.json").read_text(encoding="utf-8"))
        print(json.dumps({k: v for k, v in saved.items() if k != "results"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
