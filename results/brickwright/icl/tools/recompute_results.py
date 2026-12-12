"""Portable, standard-library-only audit of Experiment 1. Never calls an API."""

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def recompute(root):
    data = root / "output/icl-combine-model"
    latest = {}
    attempts = []
    for path in sorted((data / "runs").glob("pair-*/*/attempt-*/receipt.json")):
        row = read(path)
        attempts.append(row)
        latest[row["pair_id"], row["condition"]] = row
    assert len(latest) == 40 and len(attempts) == 45
    paired = sorted(
        p
        for p, c in latest
        if c == "0shot" and latest[p, c]["accepted"] and latest[p, "2shot"]["accepted"]
    )
    assert len(paired) == 17
    generation = {}
    for condition in ["0shot", "2shot"]:
        rows = [r for r in latest.values() if r["condition"] == condition]
        successful = [r for r in rows if r["accepted"]]
        generation[condition] = {
            "tasks": len(rows),
            "finalized": len(successful),
            "finalization_rate": len(successful) / len(rows),
            "mean_turns_all": mean(r["turns"] for r in rows),
            "mean_turns_finalized": mean(r["turns"] for r in successful),
            "mean_turns_paired": mean(latest[p, condition]["turns"] for p in paired),
            "mean_turns_excluding_pilot": mean(
                r["turns"] for r in rows if r["pair_id"] != "pair-001"
            ),
        }
    values = defaultdict(list)
    for path in sorted((data / "evaluation/vqa").glob("*/*.json")):
        row = read(path)
        graph = read(data / "evaluation/graphs" / f"{row['pair_id']}.json")
        gates = {}
        for q in graph["questions"]:
            assert q["key"] not in gates
            assert all(d in gates for d in q.get("dependencies", [])), (
                "Invalid graph order"
            )
            assert row["verdicts"][q["key"]] in {"yes", "no"}
            gates[q["key"]] = row["verdicts"][q["key"]] == "yes" and all(
                gates[d] for d in q.get("dependencies", [])
            )
        gated = sum(gates.values()) / len(gates)
        assert math.isclose(gated, row["gated"], abs_tol=1e-12)
        assert all(gates.values()) == row["all_requirements_met"]
        assert latest[row["pair_id"], row["condition"]]["accepted"]
        values[row["condition"]].append(
            {"pair_id": row["pair_id"], "gated": gated, "all": all(gates.values())}
        )
    semantic = {}
    for condition, rows in values.items():
        matched = [r for r in rows if r["pair_id"] in paired]
        semantic[condition] = {
            "scored_builds": len(rows),
            "macro_gated_vqa": mean(r["gated"] for r in rows),
            "paired_builds": len(matched),
            "paired_macro_gated_vqa": mean(r["gated"] for r in matched),
            "all_requirements_met": sum(r["all"] for r in rows),
            "all_requirements_met_rate_all_tasks": sum(r["all"] for r in rows) / 20,
        }
    order_map = read(data / "evaluation/private_blind_mapping.json")
    grouped = defaultdict(list)
    for path in sorted((data / "evaluation/blind").glob("*/*.json")):
        row = read(path)
        assert row["pair_id"] in paired
        order = order_map[row["pair_id"]][row["order_index"]]
        assert row["winner"] == order[row["choice"] - 1]
        grouped[row["pair_id"], row["rubric"]].append(row)
    blind = {}
    for rubric in ["align", "design"]:
        pairs = [rows for (p, r), rows in grouped.items() if r == rubric]
        assert len(pairs) == 17 and all(
            len(x) == 2 and {r["order_index"] for r in x} == {0, 1} for x in pairs
        )
        shares = [sum(r["winner"] == "2shot" for r in rows) / 2 for rows in pairs]
        blind[rubric] = {
            "pairs": len(pairs),
            "judgments": sum(map(len, pairs)),
            "few_shot_unanimous_wins": sum(x == 1 for x in shares),
            "zero_shot_unanimous_wins": sum(x == 0 for x in shares),
            "order_disagreements": sum(x == 0.5 for x in shares),
            "few_shot_vote_share": mean(shares),
            "zero_shot_vote_share": 1 - mean(shares),
        }
    reference = read(data / "evaluation/summary.json")
    for c in generation:
        assert (
            generation[c]["finalized"] == reference["conditions"][c]["finalized_builds"]
        )
        assert math.isclose(
            semantic[c]["macro_gated_vqa"],
            reference["conditions"][c]["gated_vqa_mean"],
            abs_tol=1e-12,
        )
        assert math.isclose(
            semantic[c]["paired_macro_gated_vqa"],
            reference["matched_vqa"][c]["gated_mean"],
            abs_tol=1e-12,
        )
        assert (
            semantic[c]["all_requirements_met"]
            == reference["conditions"][c]["all_requirements_met"]
        )
    for rubric in blind:
        assert (
            blind[rubric]["few_shot_vote_share"]
            == reference["pairwise"][rubric]["few_shot_vote_share"]
        )
    return {
        "verified_against_saved_results": True,
        "counts": {
            "pairs": 20,
            "latest_runs": 40,
            "all_attempts": 45,
            "vqa_builds": sum(map(len, values.values())),
            "paired_build_groups": 17,
            "blind_judgments": 68,
        },
        "generation": generation,
        "semantic": semantic,
        "blind": blind,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = recompute(args.root.resolve())
    text = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
