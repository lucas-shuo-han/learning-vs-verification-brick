"""Rebuild Appendix E from local data. No model, API, solver or PDF input."""
import argparse
import csv
import json
import os
from pathlib import Path
from statistics import mean, median
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
ICL = ROOT / "icl"
DIST = ROOT / "distillation"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        return list(csv.DictReader(src))


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def table(out, number, data):
    with (out / f"table{number}.csv").open("w", encoding="utf-8", newline="") as dst:
        csv.writer(dst).writerows(data)
    print(f"Table {number}")
    for row in data:
        print("  ", *row, sep="  ")


def combinations(out):
    attempts = rows(ICL / "generation_attempts.csv")
    selected = [r for r in attempts if r["selected_latest"] == "True"]
    master = rows(ICL / "results_master.csv")
    runs = {(r["pair_id"], r["condition"]): r for r in master}
    check((len(attempts), len(selected), len(master), len(runs)) == (45, 40, 40, 40),
          "Unexpected attempt or selected-run count")
    check({r["receipt"] for r in selected} == {r["receipt_path"] for r in master},
          "Attempt selection disagrees with results_master")
    data = [["Metric", "Zero-shot", "Two-shot"], ["Validated completions"],
            ["Mean turns, all 20 pairs"], ["Mean turns, excluding pilot"]]
    for arm in ("0shot", "2shot"):
        turns = []
        successes = 0
        for i in range(1, 21):
            key = (f"pair-{i:03d}", arm)
            row = runs[key]
            r = read(ICL / row["receipt_path"])
            check((r["pair_id"], r["condition"]) == key and
                  r["turns"] == int(row["turns"]) and str(r["accepted"]) == row["accepted"],
                  f"Inconsistent receipt for {key}")
            check(int(row["max_turns"]) == (200 if i == 1 else 100), "Unexpected cap")
            turns.append(r["turns"])
            successes += int(r["accepted"] and r["finalized"])
        data[1].append(f"{successes}/20 ({successes/20:.0%})")
        data[2].append(f"{mean(turns):.2f}")
        data[3].append(f"{mean(turns[1:]):.2f}")
    table(out, 5, data)
    return runs


def distillation(out):
    works = rows(DIST / "data/works.csv")
    selected = [r for r in works if r["included_in_training_selection"] == "True"]
    training = read(DIST / "configs/sft.json")
    evaluation = read(DIST / "configs/evaluation.json")
    log = rows(DIST / "results/training_metrics.csv")
    # group_samples is cumulative within each curriculum group.
    group_totals = {r["group"]: int(r["group_samples"]) for r in log}
    check(len(log) == training["observed_optimizer_updates"] and
          sum(group_totals.values()) == training["observed_decisions"],
          "Training log and checkpoint metadata disagree")
    data = [["Subset", "Trajectories", "Model decisions"]]
    for split in ("train", "validation", "test"):
        part = [r for r in works if r["split"] == split]
        data.append([split, len(part), sum(int(r["turns"]) for r in part)])
    for label, part in [("Full corpus", works), ("Selected for fine-tuning", selected)]:
        data.append([label, len(part), sum(int(r["turns"]) for r in part)])
    table(out, 6, data)
    turns = [int(r["turns"]) for r in works]
    print("Teacher decisions (min, max, median, mean):",
          min(turns), max(turns), median(turns), round(mean(turns), 2),
          "renders:", read(DIST / "data/teacher_dataset_summary.json")["referenced_images"])
    data = [["Phase", "Setting", "Value"]]
    for phase, cfg, keys in [
        ("SFT", training, "model method freeze_vision_and_merger rank alpha dropout optimizer "
         "learning_rate warmup_ratio max_grad_norm microbatch effective_batch dtype "
         "gradient_checkpointing cached_vision_features configured_epochs "
         "observed_optimizer_updates observed_decisions device"),
        ("Rollout", evaluation, "max_turns max_new_tokens temperature top_p top_k thinking")
    ]:
        data.extend([phase, k, cfg[k]] for k in keys.split())
    table(out, 7, data)
    paired = rows(DIST / "results/paired_runs.csv")
    groups = [[r for r in paired if r["model"] == model] for model in ("base", "sft_final")]
    groups.append(rows(DIST / "results/final_test.csv"))
    keys = [{(r["object_id"], r["seed"]) for r in group} for group in groups]
    check(keys[0] == keys[1] and list(map(len, keys)) == [9, 9, 10], "Unexpected pairs")
    data = [["Outcome", "Base validation", "SFT validation", "SFT test"]]
    reasons = ["finalized", "repeated_action", "max_turns", "model_stopped"]
    for group in groups:
        check(all(r["infrastructure_error"] == "False" and r["stop_reason"] in reasons
                  and (r["finalized"] == "True") == (r["stop_reason"] == "finalized")
                  for r in group), "Unknown rollout outcome")
    for reason in reasons:
        data.append([reason] + [f"{sum(r['stop_reason'] == reason for r in g)}/{len(g)}"
                                for g in groups])
    table(out, 8, data)


def gallery(out, runs):
    from PIL import Image
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # Presentation crops (x, y, width, height) in the saved renders.
    panels = [
        (1, "Armored knight seated on a throne of swords", (1013, 922), (403, 454, 2265, 2163)),
        (2, "Penguin king riding a green blob", (939, 1019), (673, 172, 1724, 2729)),
        (5, "Hamburger car with a duck-shaped front", None, (492, 657, 2087, 1757)),
        (12, "Toy train hauling a money tree", (1005, 1024), (490, 537, 2091, 1999)),
        (15, "Farmhouse beside a shark-filled waterspout", None, (293, 607, 2485, 1859)),
        (18, "Balloon dog with a pastry body and rainbow trail", None, (358, 389, 2354, 2293)),
    ]
    fig = plt.figure(figsize=(5.5, 7.43))
    for j, title in enumerate(["Example A", "Example B", "Two-shot output"]):
        fig.text((j + .5)/3, .975, title, ha="center", family="serif", weight="bold", size=10)
    for i, (n, caption, crop_b, crop_result) in enumerate(panels):
        row = runs[f"pair-{n:03d}", "2shot"]
        files = [ICL/"output/icl-combine-model/examples"/row[k]/"hero-public.png"
                 for k in ("source_a", "source_b")] + [ICL/row["hero_path"]]
        y = .838 - .16*i
        for j, file in enumerate(files):
            ax = fig.add_axes([j/3+.015, y, .303, .124])
            with Image.open(file) as im:
                if j == 1 and crop_b:
                    im = im.crop((0, 0, *crop_b))
                if j == 2:
                    x, top, w, h = crop_result
                    im = im.crop((x, top, x+w, top+h))
                ax.imshow(im)
            ax.axis("off")
        fig.text(.5, y-.022, caption, ha="center", size=9, family="serif")
    fig.savefig(out/"figure8.pdf", dpi=360)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT.parents[1]/"output/brickwright")
    args = parser.parse_args()
    out = args.out.resolve()
    check(not (out == ROOT or ROOT in out.parents), "Use an output folder outside the snapshot")
    out.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(out / ".mplconfig"))
    for script in (ICL/"tools/verify_bundle.py", DIST/"scripts/verify_bundle.py"):
        subprocess.run([sys.executable, str(script)], check=True)
    runs = combinations(out)
    distillation(out)
    gallery(out, runs)
    subprocess.run([sys.executable, str(DIST/"scripts/plot_loss.py"),
                    "--output", str(out/"figure9.png")], check=True)
    print("Appendix E outputs:", out)


if __name__ == "__main__":
    main()
