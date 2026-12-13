"""Export audited teacher requests to portable prompt/completion JSONL and raw PNGs.

No model loading, image preprocessing, tokenization, or teacher API calls.
"""
import argparse
import base64
import copy
import hashlib
import json
from collections import Counter
from pathlib import Path
import shutil
import struct

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / 'brickwright-brickgpt'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def split_for(object_id):
    bucket = int(digest(('brickwright-sft-v1:42:' + object_id).encode())[:8], 16) % 10000
    return 'train' if bucket < 9000 else 'validation' if bucket < 9500 else 'test'


def normalize_message(message, image_registry):
    role = message['role']
    assert role in {'system', 'user', 'assistant', 'tool'}, f'unsupported role {role}'
    out = {'role': role}
    content = message.get('content')
    if isinstance(content, list):
        parts = []
        for part in content:
            kind = part['type']
            if kind == 'text':
                parts.append({'type': 'text', 'text': part['text']})
            elif kind == 'image_url':
                url = part['image_url']['url']
                assert url.startswith('data:image/png;base64,'), 'unsupported_image_format'
                data = base64.b64decode(url.split(',', 1)[1], validate=True)
                h = digest(data)
                assert h in image_registry, 'request_image_not_in_archive'
                assert data == image_registry[h].read_bytes(), 'request_asset_mismatch'
                parts.append({'type': 'image', 'image': f'images/{h}.png'})
            else:
                raise ValueError(f'unsupported content type: {kind}')
        out['content'] = parts
    else:
        assert content is None or isinstance(content, str), 'invalid_content'
        out['content'] = content or ''
    if message.get('tool_calls'):
        calls = []
        for call in message['tool_calls']:
            function = call['function']
            arguments = function['arguments']
            if isinstance(arguments, str):
                arguments = json.loads(arguments)
            assert isinstance(arguments, dict), 'tool_arguments_not_object'
            calls.append({'id': call['id'], 'type': 'function', 'function': {
                'name': function['name'], 'arguments': arguments}})
        out['tool_calls'] = calls
    if role == 'tool':
        out['tool_call_id'] = message['tool_call_id']
        if message.get('name'):
            out['name'] = message['name']
    return out


def validate_history(messages, tool_names):
    pending = {}
    for message in messages:
        for call in message.get('tool_calls', []):
            assert call['function']['name'] in tool_names, 'unknown_tool'
            assert call['id'] not in pending, 'duplicate_pending_call'
            pending[call['id']] = call['function']['name']
        if message['role'] == 'tool':
            call_id = message['tool_call_id']
            assert call_id in pending, 'unmatched_tool_result'
            if message.get('name'):
                assert message['name'] == pending[call_id], 'tool_name_mismatch'
            del pending[call_id]
    assert not pending, 'unanswered_tool_calls_in_prompt'


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--selection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    selection = read(args.selection)
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    (out / 'images').mkdir()
    (out / 'provenance').mkdir()
    stats = {'schema_version': 1, 'source_snapshot_utc': selection['snapshot_utc'],
             'image_processing': 'original PNG bytes only; no resize, processor, embeddings or tokenization',
             'reasoning_policy': 'remove reasoning_content and thinking_blocks from both history and target; originals remain in teacher archive',
             'loss_policy': 'completion only; prior assistant, system, user, tool and images are context',
             'split_policy': 'sha256(brickwright-sft-v1:42:object_id), 90/5/5 hash buckets; stable for future additions',
             'semantic_quality': 'technical success; no independent semantic review',
             'objects_by_split': Counter(), 'turns_by_split': Counter(),
             'image_turns_by_split': Counter(), 'target_tools': Counter(),
             'quarantined': [], 'skipped_turns': [], 'text_characters': [],
             'images_per_turn': [], 'referenced_images': 0}
    files = {s: (out / f'{s}.jsonl').open('w', encoding='utf-8', newline='\n')
             for s in ['train', 'validation', 'test']}
    splits = []
    image_files = {}
    try:
        for number, selected in enumerate(selection['selected'], 1):
            record = DATA / selected['record']
            sample = selected['sample']
            registry = {p.stem: p for p in (record / 'assets/images').glob('*.png')}
            split = split_for(sample['object_id'])
            rows = []
            try:
                requests = sorted((record / 'requests').glob('*/request.json'))
                assert len(requests) == selected['audit']['requests'], 'request_count_changed'
                for request_path in requests:
                    turn = int(request_path.parent.name)
                    request = read(request_path)
                    response = read(request_path.parent / 'response.json')
                    choice = response['choices'][0]
                    if choice.get('finish_reason') == 'length':
                        stats['skipped_turns'].append({'sample_id': sample['sample_id'], 'turn': turn, 'reason': 'truncated_response'})
                        continue
                    prompt = [normalize_message(m, registry) for m in request['messages']]
                    target = normalize_message(choice['message'], registry)
                    assert target['role'] == 'assistant', 'target_not_assistant'
                    assert target.get('content') or target.get('tool_calls'), 'empty_target'
                    tools = copy.deepcopy(request['tools'])
                    names = {t['function']['name'] for t in tools}
                    validate_history(prompt, names)
                    assert all(c['function']['name'] in names for c in target.get('tool_calls', [])), 'unknown_target_tool'
                    images = [p['image'] for m in prompt if isinstance(m.get('content'), list)
                              for p in m['content'] if p['type'] == 'image']
                    rows.append({'id': f"{sample['sample_id']}:{Path(selected['attempt']).name}:{turn:04d}",
                                 'prompt': prompt, 'completion': [target], 'tools': tools, 'images': images,
                                 'metadata': {'sample_id': sample['sample_id'], 'object_id': sample['object_id'],
                                              'category_id': sample['category_id'], 'attempt': selected['attempt'],
                                              'record': selected['record'], 'turn': turn, 'split': split,
                                              'request_sha256': digest(request_path.read_bytes()),
                                              'response_sha256': digest((request_path.parent / 'response.json').read_bytes()),
                                              'semantic_review': selected['semantic_review']}})
            except Exception as exc:
                stats['quarantined'].append({'sample_id': sample['sample_id'], 'record': selected['record'], 'reason': str(exc)})
                continue
            assert rows, 'no_valid_turns'
            for row in rows:
                for relative in row['images']:
                    h = Path(relative).stem
                    if relative not in image_files:
                        source = registry[h]
                        assert digest(source.read_bytes()) == h, 'asset_hash_mismatch'
                        shutil.copyfile(source, out / relative)
                        image_files[relative] = h
                files[split].write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')
                stats['turns_by_split'][split] += 1
                stats['image_turns_by_split'][split] += bool(row['images'])
                stats['images_per_turn'].append(len(row['images']))
                stats['text_characters'].append(len(json.dumps({'prompt': row['prompt'], 'completion': row['completion'], 'tools': row['tools']}, ensure_ascii=False)))
                stats['target_tools'].update(c['function']['name'] for c in row['completion'][0].get('tool_calls', []))
            stats['objects_by_split'][split] += 1
            splits.append({'sample_id': sample['sample_id'], 'object_id': sample['object_id'], 'split': split, 'turns': len(rows)})
            write_json(out / 'provenance' / f"{sample['sample_id']}.json", selected)
            if number % 20 == 0:
                print(f'exported {number}/{len(selection["selected"])} trajectories', flush=True)
    finally:
        for f in files.values():
            f.close()
    for key in ['text_characters', 'images_per_turn']:
        values = sorted(stats[key])
        stats[key] = {str(p): values[min(len(values)-1, int((len(values)-1)*p/100))] if values else None for p in [0, 50, 90, 95, 99, 100]}
    stats['referenced_images'] = len(image_files)
    stats['image_dimensions'] = Counter()
    stats['image_bytes'] = 0
    for relative in image_files:
        p = out / relative
        with p.open('rb') as f:
            header = f.read(24)
        assert header[:8] == b'\x89PNG\r\n\x1a\n', 'not_png'
        width, height = struct.unpack('>II', header[16:24])
        stats['image_dimensions'][f'{width}x{height}'] += 1
        stats['image_bytes'] += p.stat().st_size
    write_json(out / 'split_manifest.json', splits)
    stats['jsonl_bytes'] = sum((out / f'{s}.jsonl').stat().st_size for s in files)
    write_json(out / 'summary.json', stats)
    (out / 'README.md').write_text('''# Brickwright multimodal LoRA preparation dataset

This is a portable, untokenized prompt/completion dataset, not precomputed model inputs.
No model, image processor, visual encoder, resizing or GPU was used.

- train.jsonl / validation.jsonl / test.jsonl: one teacher decision per row.
- prompt: actual request history, with reasoning fields removed.
- completion: one new assistant message; supervise this field only.
- tools: actual JSON tool schemas for this request.
- images: ordered image references, including repeated history references.
- Image message parts use {"type":"image","image":"images/<sha256>.png"}.
- Image paths are relative to THIS dataset root, not the process working directory.
- images/: original PNG bytes, deduplicated by SHA-256; only images actually in requests.
- Tool function arguments are dictionaries rather than API JSON strings.
- metadata/provenance: source IDs, request/response hashes, audit status and record paths.
- split_manifest.json: object-level stable hash split; one successful attempt per object.
- summary.json: counts, image dimensions, character counts (NOT tokenizer lengths), exclusions.
- SHA256SUMS: checksums of every payload file.

Original teacher reasoning remains in the local raw archive; it is omitted from training
history and targets in this export. No future tool result or final image is added to a prompt.
No text truncation or image resampling has been performed. Technical finalize success is
not independent semantic approval. Quarantined trajectories are listed in summary.json.

Before training, the loader must resolve relative images and load them for the chosen
Qwen processor/collator, apply its official tool/chat template, and mask prompt tokens.
Do not assume passing raw JSONL directly to SFTTrainer automatically handles image paths
or completion-only multimodal masking. Validate actual labels and a real multimodal batch.
No base64 image strings, pixel tensors, image embeddings or token IDs are stored here.
''', encoding='utf-8')
    with (out / 'SHA256SUMS').open('w', encoding='ascii', newline='\n') as f:
        for p in sorted(out.rglob('*')):
            if p.is_file() and p.name != 'SHA256SUMS':
                f.write(f'{digest(p.read_bytes())}  {p.relative_to(out).as_posix()}\n')
    print(json.dumps(stats, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
