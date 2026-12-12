"""Durable raw requests, images and tool states for future trajectory training."""

import base64
import hashlib
import json
import time
from pathlib import Path
from typing import Any


def dump(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Archive:
    def __init__(self, path: Path):
        self.path = path
        self.requests = 0
        self.events = 0
        self.assets: list[dict[str, Any]] = []

    def event(self, kind: str, **data: Any) -> None:
        self.events += 1
        row = {"event": self.events, "time": time.time(), "kind": kind, **data}
        with (self.path / "audit.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    def image(self, data: bytes, **metadata: Any) -> str:
        sha = digest(data)
        file = self.path / "assets/images" / f"{sha}.png"
        file.parent.mkdir(parents=True, exist_ok=True)
        if not file.exists():
            file.write_bytes(data)
        row = {
            "path": file.relative_to(self.path).as_posix(),
            "sha256": sha,
            "bytes": len(data),
            **metadata,
        }
        self.assets.append(row)
        dump(self.path / "assets/index.json", self.assets)
        return sha

    def request(self, kwargs: dict[str, Any], source_sha256: str) -> Path:
        self.requests += 1
        folder = self.path / "requests" / f"{self.requests:04d}"
        # This is before credential routing; the key must never be persisted.
        safe = {
            k: v for k, v in kwargs.items() if k not in {"api_key", "headers", "client"}
        }
        dump(folder / "request.json", safe)
        for i, message in enumerate(kwargs.get("messages", [])):
            if not isinstance(message.get("content"), list):
                continue
            for part in message["content"]:
                url = part.get("image_url", {}).get("url", "")
                if url.startswith("data:image/"):
                    data = base64.b64decode(url.split(",", 1)[1])
                    origin = next(
                        (
                            a.get("source_sha256")
                            for a in self.assets
                            if a["sha256"] == digest(data) and a.get("kind") == "render"
                        ),
                        None,
                    )
                    self.image(
                        data,
                        request=self.requests,
                        message_index=i,
                        source_sha256=origin,
                        request_source_sha256=source_sha256,
                        kind="request_image",
                    )
        dump(
            folder / "metadata.json",
            {"source_sha256": source_sha256, "time": time.time()},
        )
        return folder

    def tool(self, record, name: str, arguments: dict, outcome) -> None:
        folder = self.path / "tool_states" / f"{self.events + 1:04d}-{name}"
        folder.mkdir(parents=True, exist_ok=False)
        source = record.build_path.read_bytes()
        (folder / "build.py").write_bytes(source)
        dump(
            folder / "tool.json",
            {
                "name": name,
                "arguments": arguments,
                "ok": outcome.ok,
                "done": outcome.done,
                "content": outcome.content,
                "source_sha256": digest(source),
            },
        )
        if outcome.image is not None:
            self.image(
                outcome.image.read_bytes(),
                kind="render",
                tool_state=folder.relative_to(self.path).as_posix(),
                source_sha256=digest(source),
            )
        self.event(
            "tool",
            name=name,
            state=folder.relative_to(self.path).as_posix(),
            source_sha256=digest(source),
        )


def audit(path: Path) -> dict:
    from collections import Counter

    messages = [
        json.loads(s)
        for s in (path / "messages.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    calls = Counter(t["id"] for m in messages for t in m.get("tool_calls", []))
    results = Counter(m["tool_call_id"] for m in messages if m["role"] == "tool")
    requests = sorted((path / "requests").glob("*/request.json"))
    assets = (
        json.loads((path / "assets/index.json").read_text())
        if (path / "assets/index.json").exists()
        else []
    )
    assets_ok = all(
        digest((path / a["path"]).read_bytes()) == a["sha256"] for a in assets
    )
    response_count = len(list((path / "requests").glob("*/response.json")))
    return {
        "tool_pairs_complete": calls == results,
        "asset_hashes_match": assets_ok,
        "requests": len(requests),
        "responses": response_count,
        "assets": len(assets),
        "complete": calls == results and assets_ok and len(requests) == response_count,
    }
