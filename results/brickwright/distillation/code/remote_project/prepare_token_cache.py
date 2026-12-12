"""Tokenize once using official templates and cached image grids; never decode PNG per turn."""
import argparse
import json
from pathlib import Path


def render_and_tokenize(processor, row, vision_manifest):
    import torch
    grids = [vision_manifest['entries'][Path(p).stem]['grid_thw'][0] for p in row['images']]
    prefix = processor.apply_chat_template(row['prompt'], tools=row['tools'], tokenize=False,
                                          add_generation_prompt=True, enable_thinking=False)
    full = processor.apply_chat_template(row['prompt'] + row['completion'], tools=row['tools'], tokenize=False,
                                        add_generation_prompt=False, enable_thinking=False)
    assert full.startswith(prefix), 'Template prompt/completion prefix mismatch'
    def expand(text):
        pieces = text.split(processor.image_token)
        assert len(pieces) - 1 == len(grids), 'Image placeholder count mismatch'
        expanded = pieces[0]
        for grid, suffix in zip(grids, pieces[1:]):
            replacement = processor.replace_image_token({'image_grid_thw': torch.tensor([grid])}, 0)
            expanded += replacement + suffix
        return expanded
    prefix_ids = processor.tokenizer(expand(prefix), add_special_tokens=False)['input_ids']
    ids = processor.tokenizer(expand(full), add_special_tokens=False)['input_ids']
    assert ids[:len(prefix_ids)] == prefix_ids, 'Token boundary mismatch'
    assert len(ids) > len(prefix_ids), 'Empty completion'
    mm_types = processor.create_mm_token_type_ids([ids])[0]
    return {'input_ids': torch.tensor(ids, dtype=torch.int32),
            'mm_token_type_ids': torch.tensor(mm_types, dtype=torch.uint8),
            'prompt_length': torch.tensor([len(prefix_ids)], dtype=torch.int32)}, grids


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--vision-cache', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    from safetensors.torch import save_file
    from transformers import AutoProcessor
    import torch
    torch.set_num_threads(4)
    processor = AutoProcessor.from_pretrained(args.model_dir, local_files_only=True)
    vision_manifest = json.loads((args.vision_cache / 'manifest.json').read_text())
    snapshot = json.loads((args.model_dir / 'verified_snapshot.json').read_text())
    assert vision_manifest['complete'] and not vision_manifest['limited_run'], 'Full vision cache required'
    assert snapshot['revision'] == vision_manifest['identity']['revision'], 'Model/cache version mismatch'
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'tokens').mkdir()
    counts = {}
    lengths = []
    for split in ['train', 'validation', 'test']:
        count = 0
        with (args.dataset / f'{split}.jsonl').open() as source, (args.output / f'{split}.jsonl').open('w') as dest:
            for line in source:
                row = json.loads(line)
                tensors, grids = render_and_tokenize(processor, row, vision_manifest)
                file = 'tokens/' + row['id'].replace(':', '_') + '.safetensors'
                save_file(tensors, args.output / file, metadata={'vision_fingerprint': vision_manifest['fingerprint']})
                dest.write(json.dumps({'id': row['id'], 'file': file, 'images': row['images'], 'grid_thw': grids,
                                       'length': tensors['input_ids'].numel(), 'metadata': row['metadata']}) + '\n')
                lengths.append(tensors['input_ids'].numel())
                count += 1
                if count % 250 == 0:
                    print(split, count, flush=True)
                if args.limit and count >= args.limit:
                    break
        counts[split] = count
    manifest = {'repo': snapshot['repo'], 'revision': snapshot['revision'], 'vision_fingerprint': vision_manifest['fingerprint'],
                'counts': counts, 'max_tokens': max(lengths), 'limited_run': args.limit is not None,
                'loss_policy': 'completion only', 'truncation': 'none', 'template_token_equivalence_checked': True}
    (args.output / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest, indent=2), flush=True)


if __name__ == '__main__':
    main()
