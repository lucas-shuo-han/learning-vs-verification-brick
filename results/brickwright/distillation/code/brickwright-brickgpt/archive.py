"""Observational, durable recording; no changes to the model conversation."""

import base64
import hashlib
import json
import os
import time
from collections import Counter
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(value, ensure_ascii=False, indent=2, default=str)
    secret = os.environ.get("DS_API")
    if secret:
        text = text.replace(secret, "<redacted>")
    temporary = path.with_name(path.name + f".{os.getpid()}.tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def safe_request(value):
    if isinstance(value, dict):
        return {k: safe_request(v) for k, v in value.items()
                if k.lower() not in {"api_key", "authorization", "headers", "client"}}
    if isinstance(value, list):
        return [safe_request(v) for v in value]
    return value


class Archive:
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self.requests = 0
        self.tools = 0
        self.assets = []
        self.pending_call_ids = []

    def event(self, kind, **data):
        with (self.path / "audit.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps({"time": time.time(), "kind": kind, **data}, default=str) + "\n")

    def image(self, data, **metadata):
        sha = digest(data)
        relative = f"assets/images/{sha}.png"
        path = self.path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(data)
        self.assets.append({"path": relative, "sha256": sha, **metadata})
        dump(self.path / "assets/index.json", self.assets)
        return relative

    def request(self, kwargs, source_sha256):
        self.requests += 1
        folder = self.path / "requests" / f"{self.requests:04d}"
        dump(folder / "request.json", safe_request(kwargs))
        references = []
        for i, message in enumerate(kwargs.get("messages", [])):
            content = message.get("content")
            if not isinstance(content, list):
                continue
            for part in content:
                url = part.get("image_url", {}).get("url", "")
                if url.startswith("data:image/"):
                    data = base64.b64decode(url.split(",", 1)[1])
                    references.append(self.image(data, kind="request_image", turn=self.requests,
                                                 message_index=i, request_source_sha256=source_sha256))
        dump(folder / "metadata.json", {"time": time.time(), "source_sha256": source_sha256,
                                        "images": references})
        self.event("request", turn=self.requests, source_sha256=source_sha256)
        return folder

    @staticmethod
    def inventory(record):
        return {p.relative_to(record.out_dir).as_posix(): digest(p.read_bytes())
                for p in record.out_dir.rglob("*") if p.is_file()}

    def tool(self, record, name, arguments, outcome, call_id, before=None):
        self.tools += 1
        folder = self.path / "tool_states" / f"{self.tools:04d}-{name}"
        folder.mkdir(parents=True, exist_ok=False)
        source = record.build_path.read_bytes()
        (folder / "build.py").write_bytes(source)
        images = []
        changed = []
        before = before or {}
        for file in sorted(record.out_dir.rglob("*")):
            if not file.is_file():
                continue
            relative = file.relative_to(record.out_dir).as_posix()
            data = file.read_bytes()
            final_image = name == "finalize" and relative == "build.png"
            if digest(data) == before.get(relative) and file != outcome.image and not final_image:
                continue
            if file.suffix.lower() == ".png":
                images.append(self.image(data, kind="tool_image", turn=self.requests, tool=name,
                                         tool_call_id=call_id, tool_state=folder.name,
                                         original_path=relative, source_sha256=digest(source),
                                         returned_by_tool=file == outcome.image))
            else:
                destination = folder / "out" / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                changed.append(relative)
        dump(folder / "tool.json", {"turn": self.requests, "tool_call_id": call_id, "name": name,
                                    "arguments": arguments, "ok": outcome.ok, "done": outcome.done,
                                    "content": outcome.content, "source_sha256": digest(source),
                                    "report": outcome.report.model_dump() if outcome.report else None,
                                    "images": images, "changed_artifacts": changed})
        self.event("tool", turn=self.requests, tool_call_id=call_id, name=name,
                   state=folder.relative_to(self.path).as_posix(), source_sha256=digest(source))

    def audit(self):
        messages_path = self.path / "messages.jsonl"
        messages = [json.loads(line) for line in messages_path.read_text(encoding="utf-8").splitlines()] if messages_path.exists() else []
        calls = Counter(tc["id"] for m in messages for tc in m.get("tool_calls", []))
        results = Counter(m["tool_call_id"] for m in messages if m["role"] == "tool")
        requests = len(list((self.path / "requests").glob("*/request.json")))
        responses = len(list((self.path / "requests").glob("*/response.json")))
        index = self.path / "assets/index.json"
        assets = json.loads(index.read_text(encoding="utf-8")) if index.exists() else []
        hashes = all((self.path / row["path"]).is_file()
                     and digest((self.path / row["path"]).read_bytes()) == row["sha256"] for row in assets)
        indexed_paths = {a["path"] for a in assets}
        events_path = self.path / "audit.jsonl"
        events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()] if events_path.exists() else []
        executed = [event for event in events if event["kind"] == "tool"]
        executed_results = Counter(m["tool_call_id"] for m in messages
                                   if m["role"] == "tool" and not m.get("content", "").startswith("skipped:"))
        snapshots_ok = executed_results == Counter(e["tool_call_id"] for e in executed)
        result_names = {m["tool_call_id"]: m.get("name") for m in messages if m["role"] == "tool"}
        for event in executed:
            folder = self.path / event["state"]
            if not (folder / "tool.json").exists() or not (folder / "build.py").exists():
                snapshots_ok = False
                continue
            saved = json.loads((folder / "tool.json").read_text(encoding="utf-8"))
            snapshots_ok &= (saved["tool_call_id"] == event["tool_call_id"]
                             and saved["name"] == event["name"]
                             and event["name"] == result_names.get(event["tool_call_id"])
                             and set(saved.get("images", [])) <= indexed_paths
                             and saved["source_sha256"] == digest((folder / "build.py").read_bytes()))
        return {"requests": requests, "responses": responses, "images": len(assets),
                "tool_pairs_complete": calls == results, "asset_hashes_match": hashes,
                "tool_snapshots_complete": snapshots_ok,
                "complete": calls == results and hashes and snapshots_ok and requests == responses}
