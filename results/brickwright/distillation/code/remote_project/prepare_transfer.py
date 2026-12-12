"""Freeze and audit completed successful teacher attempts without editing source data."""
import hashlib
import importlib.util
import json
from pathlib import Path
from datetime import datetime, timezone
import tarfile

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / 'brickwright-brickgpt'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()

def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = ROOT / 'output' / ('success_snapshot_' + stamp)
    out.mkdir(parents=True, exist_ok=False)
    spec = importlib.util.spec_from_file_location('teacher_archive', DATA / 'archive.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    manifest = {r['sample_id']: r for r in map(json.loads, (DATA / 'manifest.jsonl').read_text(encoding='utf-8').splitlines())}
    receipts = sorted((DATA / 'runs').glob('sample-*/attempt-*/receipt.json'))
    selected, excluded, files, objects = [], [], {}, set()
    for receipt_path in receipts:
        receipt = read(receipt_path)
        if not receipt.get('finalized') or receipt.get('stop_reason') != 'finalized' or receipt.get('error'):
            excluded.append({'attempt': receipt_path.parent.relative_to(DATA).as_posix(), 'reason': 'not_successful'})
            continue
        try:
            sample = manifest[receipt['sample_id']]
            records = list((receipt_path.parent / 'records').iterdir())
            records = [p for p in records if p.is_dir()]
            assert len(records) == 1, 'ambiguous_record'
            record = records[0]
            audit = module.Archive(record).audit()
            assert audit['complete'], 'archive_incomplete'
            report = read(record / 'out' / 'report.json')
            source_hash = sha(record / 'build.py')
            meta = read(record / 'meta.json')
            assert meta.get('finalized') and meta.get('validated_source_sha256') == source_hash and meta.get('exported_source_sha256') == source_hash, 'validated_exported_source_mismatch'
            assert report.get('ok') and report.get('source_sha256') == source_hash, 'final_report_mismatch'
            finalize = [read(p) for p in (record / 'tool_states').glob('*/tool.json') if read(p).get('name') == 'finalize']
            assert any(t.get('ok') and t.get('done') and t.get('source_sha256') == source_hash for t in finalize), 'finalize_mismatch'
            assert read(receipt_path) == receipt, 'receipt_changed'
            if sample['object_id'] in objects:
                excluded.append({'attempt': receipt_path.parent.relative_to(DATA).as_posix(), 'reason': 'duplicate_success_object'})
                continue
            objects.add(sample['object_id'])
            selected.append({'sample': sample, 'attempt': receipt_path.parent.relative_to(DATA).as_posix(), 'record': record.relative_to(DATA).as_posix(), 'turns': receipt['turns'], 'semantic_review': receipt.get('semantic_review'), 'audit': audit})
            for p in receipt_path.parent.rglob('*'):
                if p.is_file() and '__pycache__' not in p.parts:
                    files[p.relative_to(DATA).as_posix()] = p
        except Exception as exc:
            excluded.append({'attempt': receipt_path.parent.relative_to(DATA).as_posix(), 'reason': str(exc)})
        if len(selected) and len(selected) % 25 == 0:
            print(f'audited successes: {len(selected)}', flush=True)
    for name in ['README.md', 'manifest.jsonl', 'dataset.json', 'source_snapshot.json', 'system_message.json', 'tools.json', 'preflight.json', 'archive.py']:
        p = DATA / name
        if p.is_file():
            files[name] = p
    for p in (DATA / 'source').rglob('*'):
        if p.is_file() and '__pycache__' not in p.parts:
            files[p.relative_to(DATA).as_posix()] = p
    summary = {'snapshot_utc': stamp, 'receipt_count_at_scan': len(receipts), 'selected_objects': len(selected), 'selected_turns': sum(r['turns'] for r in selected), 'file_count': len(files), 'source_bytes': sum(p.stat().st_size for p in files.values()), 'selection': 'finalized, no error, fresh archive audit, final report and finalize source hash match; one successful attempt per object', 'semantic_quality': 'not independently reviewed', 'selected': selected, 'excluded': excluded}
    (out / 'selection.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('selected','excluded')}, ensure_ascii=False), flush=True)
    checksums = out / 'SHA256SUMS'
    package = out / 'teacher_success.tar.gz'
    with checksums.open('w', encoding='utf-8', newline='\n') as hashes, tarfile.open(package, 'w:gz', compresslevel=1) as tar:
        for i, (relative, p) in enumerate(sorted(files.items()), 1):
            hashes.write(f'{sha(p)}  {relative}\n')
            tar.add(p, arcname=relative, recursive=False)
            if i % 2000 == 0:
                print(f'packed {i}/{len(files)} files', flush=True)
    (out / 'PACKAGE_SHA256').write_text(f'{sha(package)}  {package.name}\n', encoding='ascii')
    print(f'READY {out} archive_bytes={package.stat().st_size}', flush=True)

if __name__ == '__main__':
    main()
