"""DeepSeek adaptation of BrickBench VQA and double-order blind judging."""

import argparse
import base64
import csv
import json
import os
import subprocess
import sys
import time
import traceback
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

from .combine_archive import dump
from .combine_data import OUTPUT, ROOT
from .combine_eval_core import (
    EVAL,
    MODEL,
    constants,
    freeze_manifest,
    paired_orders,
    parse_choice,
    parse_vqa,
    score_vqa,
    validate_graph,
)


def call(key, content, parser, json_mode=False):
    from brickwright.driver.completion import litellm_complete

    folder = EVAL / "calls" / key
    final = folder / "parsed.json"
    if final.exists():
        return json.loads(final.read_text(encoding="utf-8"))
    messages = [{"role": "user", "content": content}]
    kwargs = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0,
        "max_tokens": 16384,
        "timeout": 240,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    previous = len([p for p in folder.glob("call-*") if p.is_dir()])
    if previous >= 3:
        # Recovery after no valid final answer: more room for the same judge,
        # without revisiting any successfully parsed score.
        kwargs["max_tokens"] = 65536
        kwargs["timeout"] = 900
    for attempt in range(3):
        slot = folder / f"call-{previous + attempt + 1:02d}"
        # Successful parsed calls are reused. All errors/invalid replies remain visible.
        slot.mkdir(parents=True, exist_ok=True)
        dump(slot / "request.json", kwargs)
        start = time.perf_counter()
        try:
            response = litellm_complete()(**kwargs)
            dump(slot / "response.json", response.model_dump())
            dump(
                slot / "usage.json",
                {
                    "elapsed": time.perf_counter() - start,
                    "usage": response.usage.model_dump() if response.usage else None,
                    "response_model": response.model,
                    "estimated_cost_usd": response._hidden_params.get("response_cost"),
                },
            )
            result = parser(response.choices[0].message.content or "")
            dump(final, result)
            return result
        except Exception:
            dump(
                slot / "error.json",
                {
                    "traceback": traceback.format_exc(),
                    "elapsed": time.perf_counter() - start,
                },
            )
            if attempt == 2:
                raise
            time.sleep(2 ** (attempt + 1))
    raise RuntimeError("No parsed judge response")


def image_block(path):
    return {
        "type": "image_url",
        "image_url": {
            "url": "data:image/png;base64,"
            + base64.b64encode(path.read_bytes()).decode()
        },
    }


def graph_for(spec):
    path = EVAL / "graphs" / f"{spec['pair_id']}.json"
    if path.exists():
        return validate_graph(json.loads(path.read_text(encoding="utf-8")))
    prompt = (
        """Decompose this LEGO design description into a DSG-style dependency graph of atomic, visually answerable yes/no questions. Do not judge any build. Cover EVERY explicitly requested entity, attribute, count, color and spatial/action relationship without inventing requirements. Use positive questions whose desired answer is yes. Entity questions have no dependencies; attribute/relation questions depend on the entities they refer to. A missing entity must invalidate questions about it. Dependencies must reference earlier keys. Avoid compound questions: separate independently satisfiable requirements. Do not ask about physical validity, exact hidden connections, beauty, example usage or generation methods. Return JSON only: {"questions":[{"key":"q1","type":"entity|attribute|relation","question":"Is ...?","dependencies":[]},...]}. Use at most 40 questions.\nDESCRIPTION:\n"""
        + spec["target_prompt"]
    )
    graph = call(
        spec["pair_id"] + "-question-graph",
        [{"type": "text", "text": prompt}],
        lambda text: validate_graph(json.loads(text)),
        json_mode=True,
    )
    dump(path, graph)
    return graph


def vqa(build):
    dest = EVAL / "vqa" / build["pair_id"] / f"{build['condition']}.json"
    if dest.exists():
        return
    graph = json.loads(
        (EVAL / "graphs" / f"{build['pair_id']}.json").read_text(encoding="utf-8")
    )
    native = constants("vqa.py")
    text = native["HEADER"].format(
        intro="You are shown 8 views of a single LEGO build, photographed from 8 angles around it.",
        prompt=build["target_prompt"],
        answer_policy=native["BINARY"],
        questions="\n".join(
            f"{i}. {q['question']}" for i, q in enumerate(graph["questions"], 1)
        ),
        count=len(graph["questions"]),
    )
    folder = EVAL / "renders" / build["pair_id"] / build["condition"]
    content = [image_block(folder / f"eval_{i:02d}.png") for i in range(8)] + [
        {"type": "text", "text": text}
    ]
    verdicts = call(
        f"{build['pair_id']}-{build['condition']}-vqa",
        content,
        lambda answer: parse_vqa(answer, graph),
    )
    dump(
        dest,
        {
            "pair_id": build["pair_id"],
            "condition": build["condition"],
            "verdicts": verdicts,
            **score_vqa(graph, verdicts),
        },
    )


def blind(pair_id, target, rubric, order_index):
    dest = EVAL / "blind" / pair_id / f"{rubric}-{order_index}.json"
    if dest.exists():
        return
    order = paired_orders(pair_id)[order_index]
    native = constants("judge.py")
    # Native PREFACE explains that each image is a tiled four-view build.
    text = native["PREFACE"] + native[rubric.upper()].format(views=4, prompt=target)
    paths = [EVAL / "renders" / pair_id / c / "judge_four_views.png" for c in order]
    # No source examples, filenames, condition labels, code, validation, costs or turn counts reach the judge.
    content = [image_block(path) for path in paths] + [{"type": "text", "text": text}]
    choice = call(f"{pair_id}-blind-{rubric}-{order_index}", content, parse_choice)
    dump(
        dest,
        {
            "pair_id": pair_id,
            "rubric": rubric,
            "order_index": order_index,
            "winner": order[choice - 1],
            "choice": choice,
        },
    )


def summarize():
    manifest = freeze_manifest()
    vqas = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in (EVAL / "vqa").glob("*/*.json")
    ]
    votes = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in (EVAL / "blind").glob("*/*.json")
    ]
    paired: list[dict[str, Any]] = []
    for pair in manifest["paired"]:
        for rubric in ["align", "design"]:
            got = [r for r in votes if r["pair_id"] == pair and r["rubric"] == rubric]
            if len(got) != 2:
                continue
            wins = sum(r["winner"] == "2shot" for r in got)
            paired.append(
                {
                    "pair_id": pair,
                    "rubric": rubric,
                    "few_shot_vote_share": wins / 2,
                    "winner": "2shot"
                    if wins == 2
                    else "0shot"
                    if wins == 0
                    else "order_disagreement",
                }
            )
    summary = {
        "vqa_done": len(vqas),
        "vqa_total": len(manifest["builds"]),
        "blind_votes_done": len(votes),
        "blind_votes_total": len(manifest["paired"]) * 4,
        "renders_done": len(list((EVAL / "renders").glob("*/*/render.json"))),
        "render_total": len(manifest["builds"]),
        "conditions": {},
        "pairwise": {},
        "updated": time.time(),
        "missing_final_builds": manifest["missing"],
    }
    for c in ["0shot", "2shot"]:
        values = [v for v in vqas if v["condition"] == c]
        summary["conditions"][c] = {
            "n": len(values),
            "generation_denominator": 20,
            "gated_vqa_mean": sum(v["gated"] for v in values) / len(values)
            if values
            else None,
            "all_requirements_met": sum(v["all_requirements_met"] for v in values),
            "finalized_builds": sum(b["condition"] == c for b in manifest["builds"]),
        }
    summary["matched_vqa"] = {}
    for c in ["0shot", "2shot"]:
        matched = [
            v
            for v in vqas
            if v["condition"] == c and v["pair_id"] in manifest["paired"]
        ]
        summary["matched_vqa"][c] = {
            "n": len(matched),
            "planned_n": len(manifest["paired"]),
            "gated_mean": sum(v["gated"] for v in matched) / len(matched)
            if matched
            else None,
        }
    for rubric in ["align", "design"]:
        rs = [r for r in paired if r["rubric"] == rubric]
        summary["pairwise"][rubric] = {
            "paired_n": len(rs),
            "planned_pairs": len(manifest["paired"]),
            "few_shot_wins": sum(r["winner"] == "2shot" for r in rs),
            "zero_shot_wins": sum(r["winner"] == "0shot" for r in rs),
            "order_disagreements": sum(r["winner"] == "order_disagreement" for r in rs),
            "few_shot_vote_share": sum(r["few_shot_vote_share"] for r in rs) / len(rs)
            if rs
            else None,
        }
    dump(EVAL / "summary.json", summary)
    dump(EVAL / "pairwise_results.json", paired)
    for filename, rows in [("vqa_results.csv", vqas), ("pairwise_results.csv", paired)]:
        if rows:
            keys = [k for k in rows[0] if k not in {"passed", "verdicts"}]
            with (EVAL / filename).open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
    lines = [
        "# DeepSeek 视觉评测结果",
        "",
        f"高清渲染 {summary['renders_done']}/{summary['render_total']}；VQA {len(vqas)}/{len(manifest['builds'])}；盲测 {len(votes)}/{len(manifest['paired']) * 4} 次判断。",
        "",
        "| 条件 | 最终导出 / 20 | 已评测 | 平均 gated VQA | 全部要求满足 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for c, r in summary["conditions"].items():
        value = (
            f"{r['gated_vqa_mean']:.3f}"
            if r["gated_vqa_mean"] is not None
            else "待评测"
        )
        lines.append(
            f"| {c} | {r['finalized_builds']} | {r['n']} | {value} | {r['all_requirements_met']} |"
        )
    lines.extend(
        [
            "",
            "上表均值基于各自可用最终作品，分母不同。以下按双方均有最终作品的同一17组配对，避免任务构成差异：",
            "",
            "| 条件 | 配对已评测 / 17 | 配对平均 gated VQA |",
            "| --- | ---: | ---: |",
        ]
    )
    for c, r in summary["matched_vqa"].items():
        value = f"{r['gated_mean']:.3f}" if r["gated_mean"] is not None else "待评测"
        lines.append(f"| {c} | {r['n']} | {value} |")
    lines.extend(
        [
            "",
            "| 匿名比较 | 配对数 | few-shot 双顺序均胜 | zero-shot 双顺序均胜 | 顺序不一致 | few-shot 票占比 |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for rubric, r in summary["pairwise"].items():
        value = (
            f"{r['few_shot_vote_share']:.1%}"
            if r["few_shot_vote_share"] is not None
            else "待评测"
        )
        lines.append(
            f"| {rubric} | {r['paired_n']} | {r['few_shot_wins']} | {r['zero_shot_wins']} | {r['order_disagreements']} | {value} |"
        )
    lines.extend(
        [
            "",
            "VQA与盲测仅评估最终导出的作品：zero-shot缺失的3个作品单独报告，不作为视觉盲测输赢。顺序不一致不是模型允许的平局，而是交换A/B后选择不一致。",
            "",
            "采用BrickBench官方VQA与pairwise提示词，评委替换为DeepSeek；问题图由描述单独生成并冻结，不能视为人工标注。八视角使用本项目渲染器与固定相机，区别于论文的BrickNet渲染器；未使用论文的Gemma和参考系统锚点，因此不宣称复现官方ELO。",
            "",
            "这是同模型生成与评审的结果，可能存在自偏好；原始请求、回复、图片、匿名顺序映射全部保留。程序物理验证与视觉语义评测分开。",
            "",
            "方法与来源见 METHOD.md；逐项问题和答案见 graphs/、vqa/；盲测原始结果见 blind/、calls/。",
        ]
    )
    (EVAL / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


def export_images(require_judging=True):
    import zipfile

    from PIL import Image, ImageChops

    from .combine_archive import digest

    summary = summarize()
    if require_judging:
        recover_judgments()
        summary = summarize()
    judging_complete = (
        summary["vqa_done"] == summary["vqa_total"]
        and summary["blind_votes_done"] == summary["blind_votes_total"]
    )
    if summary["renders_done"] != summary["render_total"] or (
        require_judging and not judging_complete
    ):
        raise RuntimeError("Evaluation incomplete; final archive not published")
    # Center presentation layouts at native pixels; never resize or alter geometry.
    for folder in sorted((EVAL / "renders").glob("*/*")):
        receipt_path = folder / "render.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if receipt.get("presentation_centered"):
            continue
        hero = folder / "hero.png"
        with Image.open(hero) as original:
            rgb = original.convert("RGB")
            white = Image.new("RGB", rgb.size, "white")
            bounds = ImageChops.difference(rgb, white).getbbox()
            assert bounds, f"Blank rendering: {hero}"
            crop = rgb.crop(bounds)
            offset = ((rgb.width - crop.width) // 2, (rgb.height - crop.height) // 2)
            white.paste(crop, offset)
            rgb.save(folder / "hero_original.png", dpi=(300, 300))
            white.save(hero, dpi=(300, 300))
        receipt["presentation_centered"] = {
            "native_pixels": True,
            "original": "hero_original.png",
            "translation": [offset[0] - bounds[0], offset[1] - bounds[1]],
        }
        for image in receipt["images"]:
            if image["file"] == "hero.png":
                image["sha256"] = digest(hero.read_bytes())
        dump(receipt_path, receipt)
    temp = EVAL / "high_resolution_images.zip.tmp"
    with zipfile.ZipFile(
        temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1
    ) as z:
        z.write(EVAL / "METHOD.md", "METHOD.md")
        if judging_complete:
            z.write(EVAL / "RESULTS.md", "RESULTS.md")
        for folder in sorted((EVAL / "renders").glob("*/*")):
            for name in [
                "hero.png",
                "three_views.png",
                "front.png",
                "side.png",
                "top.png",
                "render.json",
                "presentation_camera.json",
            ]:
                path = folder / name
                if path.exists():
                    z.write(path, path.relative_to(EVAL / "renders").as_posix())
    os.replace(temp, EVAL / "high_resolution_images.zip")
    dump(
        EVAL / "export.json",
        {
            "complete": True,
            "images_complete": True,
            "evaluation_complete": judging_complete,
            "finished": time.time(),
            "zip": "high_resolution_images.zip",
            "builds": summary["render_total"],
        },
    )
    if require_judging:
        dump(
            EVAL / "status.json",
            {"status": "completed", "finished": time.time(), "summary": summary},
        )


def recover_judgments():
    """Fill absent judgments only, then normalize all blind votes to first valid replies."""
    manifest = freeze_manifest()
    assert all(
        (EVAL / "renders" / b["pair_id"] / b["condition"] / "render.json").exists()
        for b in manifest["builds"]
    )
    specs = json.loads((OUTPUT / "pairs.json").read_text(encoding="utf-8"))
    targets = {s["pair_id"]: s["target_prompt"] for s in specs}
    missing: list[tuple[Callable[..., Any], tuple[Any, ...]]] = []
    for build in manifest["builds"]:
        if not (
            EVAL / "vqa" / build["pair_id"] / f"{build['condition']}.json"
        ).exists():
            missing.append((vqa, (build,)))
    # Accept the earliest unambiguous explicit final choice, even if preceded
    # by explanation; never select between valid replies based on the winner.
    for pair in manifest["paired"]:
        for rubric in ["align", "design"]:
            for index in range(2):
                folder = EVAL / "calls" / f"{pair}-blind-{rubric}-{index}"
                found = False
                for response in sorted(folder.glob("call-*/response.json")):
                    message = json.loads(response.read_text(encoding="utf-8"))[
                        "choices"
                    ][0]["message"]
                    try:
                        choice = parse_choice(message.get("content") or "")
                    except AssertionError:
                        continue
                    order = paired_orders(pair)[index]
                    parsed_path = folder / "parsed.json"
                    if (
                        parsed_path.exists()
                        and json.loads(parsed_path.read_text()) != choice
                    ):
                        backup = folder / "parsed.initial_strict.json"
                        if not backup.exists():
                            backup.write_bytes(parsed_path.read_bytes())
                    dump(parsed_path, choice)
                    dump(
                        folder / "parse_policy.json",
                        {
                            "policy": "first explicit final line 1 or 2",
                            "source_response": response.relative_to(EVAL).as_posix(),
                        },
                    )
                    dump(
                        EVAL / "blind" / pair / f"{rubric}-{index}.json",
                        {
                            "pair_id": pair,
                            "rubric": rubric,
                            "order_index": index,
                            "winner": order[choice - 1],
                            "choice": choice,
                            "source_response": response.relative_to(EVAL).as_posix(),
                            "parse_policy": "First explicit final line 1 or 2; preserve explanations, never select by score",
                        },
                    )
                    found = True
                    break
                if not found:
                    missing.append((blind, (pair, targets[pair], rubric, index)))
    if missing:
        dump(
            EVAL / "status.json",
            {
                "status": "recovering_judge_output",
                "missing": len(missing),
                "max_tokens": 65536,
            },
        )
        with ThreadPoolExecutor(max_workers=5) as pool:
            futures = [pool.submit(fn, *args) for fn, args in missing]
            for future in as_completed(futures):
                future.result()
                summarize()


def run():
    manifest = freeze_manifest()
    specs = json.loads((OUTPUT / "pairs.json").read_text(encoding="utf-8"))
    dump(
        EVAL / "status.json",
        {
            "pid": os.getpid(),
            "status": "rendering_and_questions",
            "started": time.time(),
        },
    )
    dump(
        EVAL / "private_blind_mapping.json",
        {p: paired_orders(p) for p in manifest["paired"]},
    )

    def graphs():
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(graph_for, specs))

    # Questions see descriptions only; they can be frozen while geometry renders.
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(graphs)
        for index, build in enumerate(manifest["builds"]):
            folder = EVAL / "renders" / build["pair_id"] / build["condition"]
            if (folder / "render.json").exists() and json.loads(
                (folder / "render.json").read_text()
            ).get("version") == 2:
                continue
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / "render.log").open("wb") as log:
                process = subprocess.run(
                    [
                        sys.executable,
                        "-X",
                        "utf8",
                        "-m",
                        "brickwright.experiments.combine_eval_render",
                        str(index),
                    ],
                    cwd=ROOT / "brickwright",
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    timeout=300,
                    check=False,
                )
            if process.returncode:
                raise RuntimeError(
                    f"Render failed: {build['pair_id']} {build['condition']}; see {folder / 'render.log'}"
                )
            summarize()
            print("Rendered", build["pair_id"], build["condition"], flush=True)
        pending.result()
    dump(EVAL / "status.json", {"pid": os.getpid(), "status": "judging"})
    jobs: list[tuple[Callable[..., Any], tuple[Any, ...]]] = [
        (vqa, (build,)) for build in manifest["builds"]
    ]
    targets = {s["pair_id"]: s["target_prompt"] for s in specs}
    jobs += [
        (blind, (pair, targets[pair], rubric, order))
        for pair in manifest["paired"]
        for rubric in ["align", "design"]
        for order in range(2)
    ]
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(fn, *args) for fn, args in jobs]
        failures = []
        for future in as_completed(futures):
            try:
                future.result()
            except Exception:  # noqa: BLE001 -- finish independent judgments before recovery
                failures.append(traceback.format_exc())
            summarize()
    if failures:
        dump(EVAL / "judge_failures.json", failures)
        raise RuntimeError(f"{len(failures)} judgments need output recovery")
    dump(
        EVAL / "status.json",
        {"status": "completed", "finished": time.time(), "summary": summarize()},
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "mode", choices=["run", "prepare", "summary", "export", "images"]
    )
    args = parser.parse_args()
    EVAL.mkdir(parents=True, exist_ok=True)
    if args.mode == "prepare":
        print(
            json.dumps(
                {k: len(v) for k, v in freeze_manifest().items() if isinstance(v, list)}
            )
        )
    elif args.mode == "summary":
        print(json.dumps(summarize(), ensure_ascii=False, indent=2))
    elif args.mode == "export":
        try:
            export_images()
            from .combine_progress_report import write_report

            write_report()
        except Exception:
            dump(
                EVAL / "status.json",
                {"status": "error", "traceback": traceback.format_exc()},
            )
            raise
    elif args.mode == "images":
        export_images(require_judging=False)
    else:
        try:
            run()
        except Exception:
            dump(
                EVAL / "status.json",
                {"status": "error", "traceback": traceback.format_exc()},
            )
            raise


if __name__ == "__main__":
    main()
