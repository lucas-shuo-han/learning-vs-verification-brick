"""Replot recorded update losses; requires matplotlib. No training is run."""
import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'temp/sft_loss_replotted.png')
    args = parser.parse_args()
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    with (ROOT / 'results/training_metrics.csv').open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    y = [float(r['loss']) for r in rows]
    x = [int(r['step']) for r in rows]
    smooth = [sum(y[max(0, i - 9):i + 1]) / min(i + 1, 10) for i in range(len(y))]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(x, y, color='#7ea9c8', alpha=.5, linewidth=1, label='Per-update training loss')
    ax.plot(x, smooth, color='#db7928', linewidth=1.8, label='10-update moving average')
    ax.set(xlabel='Optimizer update', ylabel='Completion-token loss', title='Qwen3.5-2B supervised fine-tuning')
    ax.grid(alpha=.18)
    ax.legend(frameon=False)
    fig.tight_layout()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180)
    print(args.output)


if __name__ == '__main__':
    main()
