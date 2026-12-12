"""Frozen inputs, strict parsers and dependency-aware evaluation scoring."""

import ast
import json
import re
from pathlib import Path

from .combine_data import OUTPUT

EVAL = OUTPUT / "evaluation"
MODEL = "deepseek-v4-flash"


def constants(name):
    tree = ast.parse((EVAL / "reference/scripts" / name).read_text(encoding="utf-8"))
    return {
        n.targets[0].id: ast.literal_eval(n.value)
        for n in tree.body
        if isinstance(n, ast.Assign)
        and len(n.targets) == 1
        and isinstance(n.targets[0], ast.Name)
        and isinstance(n.value, ast.Constant)
    }


def validate_graph(graph):
    questions = graph["questions"]
    assert 1 <= len(questions) <= 40
    prior = set()
    for q in questions:
        assert q["key"] not in prior and isinstance(q["question"], str)
        assert q["type"] in {"entity", "attribute", "relation"}
        assert all(d in prior for d in q.get("dependencies", [])), (
            "Dependencies must reference earlier questions"
        )
        prior.add(q["key"])
    return graph


def parse_vqa(content, graph):
    got = {
        int(n): answer.lower()
        for n, answer in re.findall(
            r"^\s*(\d+)\s*[:.)]\s*(yes|no)\b", content, re.IGNORECASE | re.MULTILINE
        )
    }
    assert set(got) == set(range(1, len(graph["questions"]) + 1)), (
        "Missing/extra VQA answers"
    )
    return {q["key"]: got[i] for i, q in enumerate(graph["questions"], 1)}


def score_vqa(graph, verdicts):
    validate_graph(graph)
    passed = {}
    for q in graph["questions"]:
        passed[q["key"]] = verdicts[q["key"]] == "yes" and all(
            passed[d] for d in q.get("dependencies", [])
        )
    n = len(passed)
    return {
        "flat": sum(v == "yes" for v in verdicts.values()) / n,
        "gated": sum(passed.values()) / n,
        "all_requirements_met": all(passed.values()),
        "passed": passed,
        "question_count": n,
    }


def parse_choice(content):
    match = re.search(r"(?:^|\n)\s*([12])\s*\Z", content)
    assert match, "Judge must provide an unambiguous final line containing 1 or 2"
    return int(match.group(1))


def paired_orders(pair_id):
    # Deterministic per-pair randomization, then reverse. Only data URLs reach the judge.
    import hashlib

    first = (
        ["2shot", "0shot"]
        if hashlib.sha256(pair_id.encode()).digest()[0] % 2
        else ["0shot", "2shot"]
    )
    return [first, first[::-1]]


def freeze_manifest():
    from .combine_archive import digest, dump
    from .combine_runner import receipts

    path = EVAL / "manifest.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    latest = {(r["pair_id"], r["condition"]): r for r in receipts()}
    specs = json.loads((OUTPUT / "pairs.json").read_text(encoding="utf-8"))
    builds, missing = [], []
    for spec in specs:
        for condition in ["0shot", "2shot"]:
            r = latest[spec["pair_id"], condition]
            if not (r["accepted"] and r["finalized"]):
                missing.append(
                    {
                        "pair_id": spec["pair_id"],
                        "condition": condition,
                        "stop_reason": r["stop_reason"],
                    }
                )
                continue
            record = Path(r["record"])
            meta = json.loads((record / "meta.json").read_text(encoding="utf-8"))
            sha = digest((record / "build.py").read_bytes())
            assert sha == meta["exported_source_sha256"], (
                "Source changed after finalization"
            )
            builds.append(
                {
                    "pair_id": spec["pair_id"],
                    "condition": condition,
                    "record": str(record),
                    "target_prompt": spec["target_prompt"],
                    "source_sha256": sha,
                    "mesh_sha256": digest((record / "out/build.glb").read_bytes()),
                }
            )
    paired = [
        s["pair_id"]
        for s in specs
        if sum(b["pair_id"] == s["pair_id"] for b in builds) == 2
    ]
    manifest = {
        "model": MODEL,
        "builds": builds,
        "paired": paired,
        "missing": missing,
        "policy": "Finalized accepted builds only; missing final builds excluded from visual judging, reported separately",
    }
    dump(path, manifest)
    return manifest
