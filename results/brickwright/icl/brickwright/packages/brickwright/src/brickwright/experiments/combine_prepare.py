"""Freeze public Astra/BrickWright Model examples, check and render them."""

import argparse
import hashlib
import json
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

from brickwright.config import Config, Effort
from brickwright.record import Record
from brickwright.tools import finalize

from .combine_archive import dump
from .combine_data import OUTPUT, REVISION, ROOT, pair_specs, task_prompt
from .combine_runtime import CombineRuntime


def get(url):
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "BrickWright-ICL"}),
        timeout=90,
    ) as response:
        return response.read()


def prepare():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    manifest = [
        json.loads(s)
        for s in (ROOT / "data/manifest.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    specs = pair_specs()
    ids = sorted({s for p in specs for s in p["source_ids"]})
    # Read the public score table, where the later-added BrickWright rows start.
    params = urllib.parse.urlencode(
        {
            "dataset": "kulits/BrickBench-Runs",
            "config": "default",
            "split": "train",
            "offset": 3600,
            "length": 100,
        }
    )
    scores_raw = get("https://datasets-server.huggingface.co/rows?" + params)
    scores = {
        v["row"]["task"]: v["row"]
        for v in json.loads(scores_raw)["rows"]
        if v["row"]["model"] == "brickwright" and v["row"]["split"] == "model"
    }
    assert len(scores) == 100
    dump(OUTPUT / "upstream_scores.json", scores)
    for task in ids:
        row = next(
            r
            for r in manifest
            if r["model"] == "brickwright"
            and r["split"] == "model"
            and r["task"] == task
        )
        assert scores[task]["verdict"] == "valid", task
        dest = OUTPUT / "examples" / task
        dest.mkdir(parents=True, exist_ok=True)
        for asset in row["files"]:
            source = ROOT / "data" / asset["local"]
            assert hashlib.sha256(source.read_bytes()).hexdigest() == asset["sha256"]
            shutil.copyfile(source, dest / source.name)
        shutil.copyfile(ROOT / "data" / row["prompt"], dest / "prompt.txt")
        remote = f"brickwright/model/{task}"
        tree = json.loads(
            get(
                f"https://huggingface.co/api/datasets/kulits/BrickBench-Runs/tree/{REVISION}/{remote}?limit=100"
            )
        )
        for asset in tree:
            name = Path(asset["path"]).name
            if name.endswith(".py") or name == "trace.jsonl.gz":
                local = dest / name
                if not local.exists():
                    local.write_bytes(
                        get(
                            f"https://huggingface.co/datasets/kulits/BrickBench-Runs/resolve/{REVISION}/{asset['path']}"
                        )
                    )
                assert local.stat().st_size == asset["size"]
        dump(
            dest / "provenance.json",
            {**row, "upstream_score": scores[task], "revision": REVISION},
        )
    for spec in specs:
        dump(OUTPUT / "pairs" / spec["pair_id"] / "pair.json", spec)
    dump(OUTPUT / "pairs.json", specs)
    freeze_prompts()
    print(f"Prepared {len(specs)} pairs, {len(ids)} examples", flush=True)


def freeze_prompts():
    specs = pair_specs()
    for spec in specs:
        examples = [
            {
                "prompt": (OUTPUT / "examples" / task / "prompt.txt").read_text(
                    encoding="utf-8"
                ),
                "code": (OUTPUT / "examples" / task / "build.py").read_text(
                    encoding="utf-8"
                ),
            }
            for task in spec["source_ids"]
        ]
        for condition in ("0shot", "2shot"):
            config = Config(
                model="deepseek-v4-flash",
                effort=Effort.NONE,
                max_turns=100,
                max_validations=50,
                max_cost=2,
                request_timeout=240,
                build_timeout=120,
                render_timeout=300,
                subagents_enabled=False,
            )
            from .combine_archive import Archive

            runtime = CombineRuntime(examples, condition, Archive(OUTPUT))
            from .combine_runtime import messages_for

            target = {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": task_prompt(spec, condition),
                    }
                ],
            }
            messages = messages_for(
                runtime.system_message(config), target, examples, condition
            )
            dump(
                OUTPUT / "pairs" / spec["pair_id"] / f"prompt_{condition}.json",
                {"messages": messages, "tools": runtime.available_tools(config)},
            )


def validate_examples():
    summary = []
    for source in sorted((OUTPUT / "examples").glob("model-*/build.py")):
        task = source.parent.name
        receipt = source.parent / "local_validation.json"
        if receipt.exists() and json.loads(receipt.read_text())["ok"]:
            summary.append(json.loads(receipt.read_text()))
            continue
        config = Config(
            records_dir=OUTPUT / "example_checks" / task,
            build_timeout=120,
            render_timeout=300,
        )
        record = Record.create(
            config, prompt=(source.parent / "prompt.txt").read_text(encoding="utf-8")
        )
        record.write_build(source.read_text(encoding="utf-8"))
        result = finalize(record, config)
        count = result.validation.brick_count if result.validation else None
        item = {
            "task": task,
            "ok": result.ok and count is not None and count <= 400,
            "parts": count,
            "record": str(record.path),
            "report": result.model_dump(),
        }
        dump(receipt, item)
        summary.append(item)
        dump(OUTPUT / "example_validation.json", summary)
        print(task, item["ok"], count, flush=True)
    assert len(summary) == 40 and all(r["ok"] for r in summary), (
        "Source compatibility/rendering failed; inspect example_validation.json before paid generation."
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["prepare", "validate"])
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare()
    else:
        validate_examples()


if __name__ == "__main__":
    main()
