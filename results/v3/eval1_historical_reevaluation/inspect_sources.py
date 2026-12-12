"""Temporary/helper inspection script to count observations, precheck geometry, and deduplicate."""
import glob
import hashlib
import json
import os
import re
import sys

ROOT = (__import__("os").environ.get("BRICK_ROOT", __import__("os").getcwd()) + "")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'vendor', 'BrickGPT', 'src'))

from brickgpt.data.brick_library import dimensions_to_brick_id  # noqa: E402
from brickgpt.data.brick_structure import Brick, BrickStructure  # noqa: E402

LINE_RE = re.compile(r'^(\d+)x(\d+) \((\d+),(\d+),(\d+)\)$')


def precheck(text):
    if not text or not text.strip():
        return 'empty_input', None, 0
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    bricks = []
    for l in lines:
        m = LINE_RE.fullmatch(l)
        if m is None:
            return 'format_error', None, len(lines)
        h, w, x, y, z = map(int, m.groups())
        try:
            dimensions_to_brick_id(h, w)
        except ValueError:
            return 'unsupported_dimensions', None, len(lines)
        bricks.append(Brick(h=h, w=w, x=x, y=y, z=z))
    s = BrickStructure([], world_dim=20)
    for b in bricks:
        if not s.brick_in_bounds(b):
            return 'out_of_bounds', None, len(bricks)
        if s.brick_collides(b):
            return 'collision', None, len(bricks)
        s.add_brick(b)
    canon = s.to_txt()
    return 'valid_geom', hashlib.sha256(canon.encode('utf-8')).hexdigest()[:16], len(bricks)


def inspect_set(name, pairs):
    reasons = {}
    hashes = set()
    n_bricks_valid = []
    for _id, txt in pairs:
        r, h, nb = precheck(txt)
        reasons[r] = reasons.get(r, 0) + 1
        if h:
            hashes.add(h)
            n_bricks_valid.append(nb)
    avg_nb = round(sum(n_bricks_valid) / len(n_bricks_valid), 1) if n_bricks_valid else 0
    print(f'{name:30s}: total={len(pairs):4d} valid={reasons.get("valid_geom", 0):4d} '
          f'uniq_valid={len(hashes):4d} avg_nb={avg_nb:5.1f} reasons={reasons}')
    return hashes


def main():
    # A: BC-002B
    bc2b = [json.loads(l) for l in open(os.path.join(ROOT, 'results/v3/bc002b_prefix_semantics/samples.jsonl'), encoding='utf-8')]
    h_a_pre = inspect_set('A: BC-002B prefix', [(r['key'], r['prefix_text']) for r in bc2b])
    h_a_full = inspect_set('A: BC-002B full', [(r['key'], r['full_text']) for r in bc2b])

    # B: Ablation (540)
    abl = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'results/v3/physics_rule_ablation/runs/eval_ruleab_*.jsonl'))):
        stem = os.path.basename(f)[:-6]
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                abl.append((f'{stem}|{r["structure_id"]}', r['attempts'][0]['raw']))
    h_b = inspect_set('B: Ablation (540)', abl)

    # D: SR-001
    demo_pairs = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'results/v3/sr001_data_baseline/demo_runs/*.json'))):
        d = json.load(open(f, encoding='utf-8'))
        demo_pairs.append((d['case_id'], d.get('output_txt', '')))
    h_d_demo = inspect_set('D: SR-001 demo (13)', demo_pairs)

    import pyarrow as pa
    db = {}
    for dp, _dn, fns in os.walk(os.path.join(ROOT, 'data/hf_cache/AvaLovelace___stable_text2_brick')):
        for fn in fns:
            if fn == 'stable_text2_brick-test.arrow':
                tbl = pa.ipc.open_stream(pa.memory_map(os.path.join(dp, fn))).read_all()
                db = {r['structure_id']: r['bricks'] for r in tbl.select(['structure_id', 'bricks']).to_pylist()}
    s7 = [json.loads(l) for l in open(os.path.join(ROOT, 'results/v3/sr001_data_baseline/s7_selected20.jsonl'), encoding='utf-8')]
    s7_pairs = [(r['structure_id'], db[r['structure_id']]) for r in s7]
    s9 = json.load(open(os.path.join(ROOT, 'results/v3/sr001_data_baseline/s9_case.json'), encoding='utf-8'))
    h_d_ref = inspect_set('D: SR-001 ref20+case1', s7_pairs + [(s9['structure_id'], db[s9['structure_id']])])

    # E candidates
    m1 = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'results/v3/eval_m1_*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                m1.append((f, r['attempts'][0]['raw']))
    h_m1 = inspect_set('E: v3 M1 (2160)', m1)

    m2 = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'results/v3/eval_m2_*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                m2.append((f, r['attempts'][0]['raw']))
    h_m2 = inspect_set('E: v3 M2 (252)', m2)

    smk = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'results/v3/*smoke*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                raw = r['attempts'][0]['raw'] if 'attempts' in r else r.get('raw', '')
                smk.append((f, raw))
    h_smk = inspect_set('E: v3 smoke (29)', smk)

    v2_p4 = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'results/v2/p4/eval_*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                raw = r['attempts'][0]['raw'] if 'attempts' in r else r.get('raw', '')
                v2_p4.append((f, raw))
    h_v2p4 = inspect_set('E: v2/p4 eval_*.jsonl', v2_p4)

    ref_bg = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'results/ref_brickgpt/runs/*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                raw = r['attempts'][0]['raw'] if 'attempts' in r else r.get('raw', '')
                ref_bg.append((f, raw))
    h_refbg = inspect_set('E: ref_brickgpt', ref_bg)

    u_abd = h_a_pre | h_a_full | h_b | h_d_demo | h_d_ref
    print('\nUnion unique valid A+B+C+D:', len(u_abd))
    print('Union unique valid A+B+C+D + v3 M1/M2/smoke:', len(u_abd | h_m1 | h_m2 | h_smk))
    print('Union unique valid ALL:', len(u_abd | h_m1 | h_m2 | h_smk | h_v2p4 | h_refbg))


if __name__ == '__main__':
    main()
