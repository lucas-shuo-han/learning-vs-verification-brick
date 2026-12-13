"""Read-only, standard-library verification of the archived results."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8-sig'))


def rows(name):
    with (ROOT / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    manifest = read('provenance/bundle_manifest.json')
    for entry in manifest['files']:
        p = ROOT / entry['file']
        check(p.is_file(), 'Missing file: ' + entry['file'])
        check(hashlib.sha256(p.read_bytes()).hexdigest() == entry['sha256'], 'Hash mismatch: ' + entry['file'])

    works = rows('data/works.csv')
    check(len(works) == 275, 'Expected 275 works')
    check(len({r['object_id'] for r in works}) == 275, 'Duplicate object_id')
    check(sum(int(r['turns']) for r in works) == 5593, 'Decision total mismatch')
    check(Counter(r['split'] for r in works) == {'train': 247, 'validation': 17, 'test': 11}, 'Split mismatch')
    for r in works:
        bucket = int(hashlib.sha256(('brickwright-sft-v1:42:' + r['object_id']).encode()).hexdigest()[:8], 16) % 10000
        expected = 'train' if bucket < 9000 else 'validation' if bucket < 9500 else 'test'
        check(r['split'] == expected, 'Hash split mismatch')
    selected = [r for r in works if r['included_in_training_selection'] == 'True']
    check(len(selected) == 229 and sum(int(r['turns']) for r in selected) == 4317, 'Training selection mismatch')
    split = {r['object_id']: r['split'] for r in works}
    test = rows('results/final_test.csv')
    paired = rows('results/paired_runs.csv')
    check(len(test) == 10 and sum(r['stop_reason'] == 'repeated_action' for r in test) == 9, 'Main test mismatch')
    check(all(split[r['object_id']] == 'test' and r['finalized'] == 'False' for r in test), 'Test leakage or result mismatch')
    check(len(paired) == 18, 'Paired run count mismatch')
    for model, loops in [('base', 7), ('sft_final', 6)]:
        rr = [r for r in paired if r['model'] == model]
        check(len(rr) == 9 and sum(r['stop_reason'] == 'repeated_action' for r in rr) == loops, 'Paired outcome mismatch')
        check(all(split[r['object_id']] == 'validation' and r['finalized'] == 'False' for r in rr), 'Validation leakage or outcome mismatch')
    pairs = rows('results/paired_comparison.csv')
    check(len(pairs) == len({(r['sample_id'], r['seed']) for r in pairs}) == 9, 'Paired keys mismatch')
    check(len(rows('results/training_metrics.csv')) == 257, 'Training log count mismatch')
    check(abs(float(rows('results/training_metrics.csv')[-1]['loss']) - 0.342095) < 1e-5, 'Last loss mismatch')

    for p in ROOT.rglob('*.md'):
        body = re.sub(r'```.*?```', '', p.read_text(encoding='utf-8-sig'), flags=re.S)
        for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', body):
            target = unquote(target.split('#', 1)[0].strip('<>'))
            if target and '://' not in target and not target.startswith('mailto:'):
                check((p.parent / target).exists(), f'Broken link in {p.relative_to(ROOT)}: {target}')
    teacher = ROOT / 'examples/teacher_basket'
    check(len(read('examples/teacher_basket/turns.json')) == 12, 'Teacher turn count mismatch')
    transcript = (teacher / 'messages.json').read_text(encoding='utf-8')
    check('reasoning_content' not in transcript and 'data:image/' not in transcript, 'Unclean teacher example')
    for path in re.findall(r'images/[a-f0-9]{64}\.png', transcript):
        check((teacher / path).exists(), 'Missing teacher image: ' + path)
    prohibited = {'.safetensors', '.pt', '.pth', '.bin', '.ckpt'}
    check(not any(p.suffix in prohibited for p in ROOT.rglob('*') if p.is_file()), 'Model/training state included')
    print(f'PASS: {len(manifest["files"])} file hashes; 275 works / 5593 decisions; 28 evaluation runs; 257 updates; links and teacher images.')


if __name__ == '__main__':
    main()
