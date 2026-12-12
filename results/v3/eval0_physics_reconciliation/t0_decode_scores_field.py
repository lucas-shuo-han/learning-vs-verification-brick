"""EVAL-0 t0: decode the published stability_scores field."""
import os

import numpy as np
import pyarrow as pa

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
BASE = os.path.join(ROOT, 'data', 'hf_cache', 'AvaLovelace___stable_text2_brick')
OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)


def main():
    path = None
    for dirpath, _d, files in os.walk(BASE):
        for fn in files:
            if fn.endswith('.arrow') and 'test' in fn:
                path = os.path.join(dirpath, fn)
    tbl = pa.ipc.open_stream(pa.memory_map(path)).read_all()
    n = tbl.num_rows
    print('rows', n)
    for i in [0, 1, 2, 100, 2000, 4000]:
        a = np.array(tbl['stability_scores'][i].as_py(), dtype=np.float32)
        print(f'row {i}: shape={a.shape} min={a.min():.4f} max={a.max():.4f} mean={a.mean():.4f} '
              f'n>0.99={int((a > 0.99).sum())} n==0={int((a == 0).sum())} n_unique={len(np.unique(a))}')
        vals, counts = np.unique(a, return_counts=True)
        print('   top values:', [(float(v), int(c)) for v, c in list(zip(vals, counts))[:5]],
              '...', [(float(v), int(c)) for v, c in list(zip(vals, counts))[-3:]])


if __name__ == '__main__':
    main()
