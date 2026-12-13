"""Read-only, live local experiment dashboard. No model/API calls."""

import argparse
import ctypes
import hashlib
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from .combine_data import OUTPUT


def read_json(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # Workers may be in the middle of writing; retry on the next refresh.
        return default


def file_url(path):
    if not path or not path.is_file():
        return None
    return (
        "/files/"
        + quote(path.resolve().relative_to(OUTPUT.resolve()).as_posix())
        + f"?v={path.stat().st_mtime_ns}"
    )


def safe_file(relative):
    path = (OUTPUT / relative).resolve()
    if not path.is_relative_to(OUTPUT.resolve()) or not path.is_file():
        raise FileNotFoundError(relative)
    return path


def process_alive(pid):
    if not pid:
        return False
    if os.name == "nt":
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(wintypes.DWORD),
        ]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x1000, False, int(pid))
        if not handle:
            return False
        try:
            code = wintypes.DWORD()
            return bool(
                kernel.GetExitCodeProcess(handle, ctypes.byref(code))
                and code.value == 259
            )
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def run_state(pair_id, condition):
    base = OUTPUT / "runs" / pair_id / condition
    attempts = sorted(p for p in base.glob("attempt-*") if p.is_dir())
    state = {
        "condition": condition,
        "status": "pending",
        "turns": 0,
        "max_turns": 100,
        "images": [],
        "checks": [],
        "validations": 0,
        "validation": "not_run",
    }
    if not attempts:
        return state
    # An explicitly authorized retry supersedes the old environment failure.
    attempt = attempts[-1]
    state["history"] = [
        {
            "attempt": a.name,
            "stop_reason": (read_json(a / "receipt.json", {}) or {}).get("stop_reason"),
            "receipt": file_url(a / "receipt.json"),
        }
        for a in attempts[:-1]
    ]
    state["attempts"] = len(attempts)
    receipt = read_json(attempt / "receipt.json", {})
    running = read_json(attempt / "running.json", {})
    records = sorted((attempt / "records").glob("*"))
    if not records:
        state["status"] = "starting"
        return state
    record = records[-1]
    meta = read_json(record / "meta.json", {})
    config = (meta.get("generation") or {}).get("config") or {}
    state.update(
        {
            "status": ("accepted" if receipt.get("accepted") else "failed")
            if receipt
            else ("running" if process_alive(running.get("pid")) else "interrupted"),
            "max_turns": config.get("max_turns", 100),
            "finalized": bool(receipt.get("finalized")),
            "stop_reason": receipt.get("stop_reason"),
            "archive_ok": (receipt.get("archive") or {}).get("complete"),
            "record": record.relative_to(OUTPUT).as_posix(),
            "attempts": len(attempts),
            "code": file_url(record / "build.py"),
            "receipt": file_url(attempt / "receipt.json"),
            "elapsed": (receipt.get("timing") or {}).get("total")
            or max(0, time.time() - running.get("started", time.time())),
            "cost": (receipt.get("usage") or {}).get("known_cost_usd"),
        }
    )
    requests = sorted((record / "requests").glob("[0-9]*"))
    state["responses"] = sum((r / "response.json").exists() for r in requests)
    state["turns"] = receipt.get("turns", len(requests))
    if not receipt:
        log = base / f"{attempt.name}.log"
        try:
            with log.open("rb") as stream:
                stream.seek(max(0, log.stat().st_size - 16384))
                turns = re.findall(
                    r"turn (\d+) ", stream.read().decode("utf-8", errors="replace")
                )
                if turns:
                    state["turns"] = int(turns[-1])
        except OSError:
            pass
    snapshots = sorted((record / "snapshots").glob("*/report.json"))
    reports = [read_json(p) for p in snapshots]
    reports = [r for r in reports if r is not None]
    state["validations"] = receipt.get("validations", len(reports) // 2)
    # The experiment writes a native and augmented snapshot per validate call.
    try:
        current_sha = hashlib.sha256((record / "build.py").read_bytes()).hexdigest()
    except OSError:
        current_sha = None
    final_report = (
        read_json(record / "out/report.json") if receipt.get("finalized") else None
    )
    report = final_report or (reports[-1] if reports else None)
    by_sha = {r.get("source_sha256"): r for r in reports}
    if report is not None:
        is_current = bool(current_sha and report.get("source_sha256") == current_sha)
        count = report.get("brick_count")
        passed = bool(report.get("ok") and count is not None and 0 < count <= 400)
        state.update(
            {
                "validation": ("passed" if passed else "failed")
                if is_current
                else "stale",
                "parts": count,
                "checks": report.get("checks", []),
                "build_error": report.get("build_error"),
                "validation_current": is_current,
            }
        )
    # One card per original render, not per repeated image in request histories.
    assets = read_json(record / "assets/index.json", [])
    seen = set()
    for asset in assets:
        if asset.get("kind") != "render" or asset["sha256"] in seen:
            continue
        seen.add(asset["sha256"])
        tool_state = record / asset.get("tool_state", "")
        tool = read_json(tool_state / "tool.json", {})
        source_sha = asset.get("source_sha256")
        validation = by_sha.get(source_sha, {})
        args = tool.get("arguments", {})
        image = {
            "url": file_url(record / asset["path"]),
            "sha256": asset["sha256"],
            "source_sha256": source_sha,
            "current": source_sha == current_sha,
            "validated": validation.get("ok"),
            "parts": validation.get("brick_count"),
            "code": file_url(tool_state / "build.py"),
            "label": f"角度 {args['azimuth']}° / {args.get('elevation')}°"
            if "azimuth" in args
            else "多视角 / 工具返回图",
        }
        if image["url"]:
            state["images"].append(image)
    # Only a completed, finalized run gets a final-image label.
    state["final_image"] = (
        file_url(record / "out/build.png") if receipt.get("finalized") else None
    )
    state["preview"] = state["final_image"] or (
        state["images"][-1]["url"] if state["images"] else None
    )
    state["error"] = receipt.get("error")
    evaluation = OUTPUT / "evaluation"
    images = evaluation / "renders" / pair_id / condition
    rendering = read_json(images / "render.json", {})
    if rendering.get("version") == 2 and rendering.get("ok"):
        state["highres"] = {
            "hero": file_url(images / "hero.png"),
            "three_views": file_url(images / "three_views.png"),
        }
        state["preview"] = state["highres"]["hero"]
    state["semantic"] = read_json(evaluation / "vqa" / pair_id / f"{condition}.json")
    state["semantic_file"] = file_url(
        evaluation / "vqa" / pair_id / f"{condition}.json"
    )
    if state["semantic"]:
        graph = read_json(evaluation / "graphs" / f"{pair_id}.json", {})
        state["semantic"]["questions"] = [
            {
                **q,
                "answer": state["semantic"]["verdicts"].get(q["key"]),
                "credited": state["semantic"]["passed"].get(q["key"]),
            }
            for q in graph.get("questions", [])
        ]
    return state


def dashboard_state():
    pairs = []
    for spec in read_json(OUTPUT / "pairs.json", []):
        examples = []
        for task in spec["source_ids"]:
            folder = OUTPUT / "examples" / task
            checked = read_json(folder / "local_validation.json", {})
            check_record = Path(checked["record"]) if checked.get("record") else None
            examples.append(
                {
                    "id": task,
                    "prompt": (folder / "prompt.txt").read_text(encoding="utf-8"),
                    "image": file_url(folder / "build_angle.png")
                    or file_url(folder / "hero-1024.avif"),
                    "angle_ready": (folder / "build_angle.png").is_file(),
                    "hero": file_url(folder / "hero-1024.avif"),
                    "views": file_url(check_record / "out/build.png")
                    if check_record
                    else None,
                    "code": file_url(folder / "build.py"),
                    "parts": checked.get("parts"),
                }
            )
        pairs.append(
            {
                **spec,
                "examples": examples,
                "runs": [run_state(spec["pair_id"], c) for c in ["2shot", "0shot"]],
                "blind": [
                    r
                    for r in read_json(OUTPUT / "evaluation/pairwise_results.json", [])
                    if r["pair_id"] == spec["pair_id"]
                ],
            }
        )
    runs = [r for pair in pairs for r in pair["runs"]]
    archived_receipts = [
        read_json(p, {})
        for p in (OUTPUT / "runs").glob("pair-*/*/attempt-*/receipt.json")
    ]
    return {
        "updated": time.time(),
        "pairs": pairs,
        "batch": read_json(OUTPUT / "batch.json", {}),
        "summary": {
            "total": len(runs),
            "completed": sum(r["status"] in {"accepted", "failed"} for r in runs),
            "accepted": sum(r["status"] == "accepted" for r in runs),
            "running": sum(r["status"] in {"running", "starting"} for r in runs),
            "cost": sum(
                (r.get("usage") or {}).get("known_cost_usd", 0) or 0
                for r in archived_receipts
            ),
        },
        "source_renders": read_json(OUTPUT / "source_angles.json", {}),
        "evaluation": read_json(OUTPUT / "evaluation/summary.json", {}),
        "evaluation_status": read_json(OUTPUT / "evaluation/status.json", {}),
        "evaluation_report": file_url(OUTPUT / "evaluation/RESULTS.md"),
        "image_zip": file_url(OUTPUT / "evaluation/high_resolution_images.zip"),
    }


class DashboardServer(ThreadingHTTPServer):
    def __init__(self, address, handler):
        self.state_lock = threading.Lock()
        self.cached_at = 0.0
        self.cached_state = b"{}"
        super().__init__(address, handler)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        assert isinstance(self.server, DashboardServer)
        path = unquote(urlsplit(self.path).path)
        if path == "/api/state":
            try:
                with self.server.state_lock:
                    if time.monotonic() - self.server.cached_at > 3:
                        self.server.cached_state = json.dumps(
                            dashboard_state(), ensure_ascii=False
                        ).encode("utf-8")
                        self.server.cached_at = time.monotonic()
                    data = self.server.cached_state
                self.send_data(data, "application/json; charset=utf-8")
            except (OSError, ValueError) as exc:
                self.send_data(
                    json.dumps({"error": str(exc)}).encode(), "application/json", 503
                )
            return
        try:
            file = safe_file(
                "dashboard.html"
                if path in {"/", "/dashboard.html"}
                else path.removeprefix("/files/")
            )
            self.send_data(
                file.read_bytes(),
                mimetypes.guess_type(file.name)[0] or "application/octet-stream",
            )
        except (OSError, ValueError):
            self.send_error(404)

    def send_data(self, data, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            self.wfile.write(data)
        except ConnectionError:
            pass

    def log_message(self, format, *args):
        pass


def render_sources():
    from brickwright.config import Config
    from brickwright.record import Record
    from brickwright.tools.rendering import render_angle

    from .combine_archive import dump
    from .combine_runtime import render_lock

    status = {}
    for folder in sorted((OUTPUT / "examples").glob("model-*")):
        dest = folder / "build_angle.png"
        if dest.exists():
            status[folder.name] = {"ok": True, "azimuth": 315, "elevation": 30}
            continue
        checked = read_json(folder / "local_validation.json", {})
        if not checked.get("record"):
            continue
        # Reuse the validated source record; this does not alter source or validation.
        record = Record(Path(checked["record"]))
        with render_lock():
            result = render_angle(
                record, 315, 30, Config(render_timeout=300), out_path=dest
            )
        status[folder.name] = {
            "ok": result.ok,
            "error": result.error,
            "azimuth": 315,
            "elevation": 30,
        }
        dump(OUTPUT / "source_angles.json", status)
        print(folder.name, result.ok, flush=True)
    dump(OUTPUT / "source_angles.json", status)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=["serve", "render-sources"], nargs="?", default="serve"
    )
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--render-sources", action="store_true")
    args = parser.parse_args()
    if args.mode == "render-sources":
        render_sources()
        return
    url = f"http://127.0.0.1:{args.port}/"
    try:
        server = DashboardServer(("127.0.0.1", args.port), Handler)
    except OSError:
        import urllib.request

        # Reopening the launcher reuses this dashboard, never an unrelated server.
        with urllib.request.urlopen(url + "api/state", timeout=5) as response:
            assert "source_renders" in json.load(response), (
                "Port belongs to another service"
            )
        if args.open:
            webbrowser.open(url)
        return
    (OUTPUT / "dashboard_server.json").write_text(
        json.dumps({"pid": os.getpid(), "url": url}), encoding="utf-8"
    )
    if args.render_sources:
        with (OUTPUT / "source_angles.log").open("ab") as log:
            subprocess.Popen(
                [
                    sys.executable,
                    "-X",
                    "utf8",
                    "-m",
                    "brickwright.experiments.combine_dashboard",
                    "render-sources",
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
    if args.open:
        webbrowser.open(url)
    print(url, flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
