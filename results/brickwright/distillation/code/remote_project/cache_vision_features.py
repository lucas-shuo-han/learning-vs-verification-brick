"""GPU-only, model-specific frozen vision+merger cache; no training."""
import argparse
import hashlib
import json
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir', type=Path, required=True)
    parser.add_argument('--dataset', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--limit', type=int)
    args = parser.parse_args()
    import torch
    from accelerate import init_empty_weights
    from PIL import Image
    from safetensors import safe_open
    from safetensors.torch import save_file, load_file
    from transformers import AutoConfig, AutoProcessor
    from transformers.models.qwen3_5.modeling_qwen3_5 import Qwen3_5VisionModel
    if not torch.cuda.is_available():
        raise SystemExit('GPU required. Do not generate the full vision cache in the CPU-only session.')
    torch.set_num_threads(4)
    cfg = AutoConfig.from_pretrained(args.model_dir, local_files_only=True)
    processor = AutoProcessor.from_pretrained(args.model_dir, local_files_only=True)
    snapshot = json.loads((args.model_dir / 'verified_snapshot.json').read_text())
    identity = {'repo': snapshot['repo'], 'revision': snapshot['revision'], 'dtype': 'bfloat16',
                'frozen': ['vision backbone', 'merger'], 'transformers': __import__('transformers').__version__,
                'processor': processor.image_processor.to_dict()}
    fingerprint = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    args.output.mkdir(parents=True, exist_ok=True)
    manifest_path = args.output / 'manifest.json'
    if manifest_path.exists():
        assert json.loads(manifest_path.read_text())['fingerprint'] == fingerprint, 'Cache configuration mismatch'
    with init_empty_weights():
        vision = Qwen3_5VisionModel(cfg.vision_config)
    index = json.loads((args.model_dir / 'model.safetensors.index.json').read_text())['weight_map']
    weights = {}
    for shard in sorted({v for k,v in index.items() if k.startswith('model.visual.')}):
        with safe_open(args.model_dir / shard, framework='pt', device='cpu') as f:
            for key in f.keys():
                if key.startswith('model.visual.'):
                    weights[key.removeprefix('model.visual.')] = f.get_tensor(key).to(dtype=torch.bfloat16, device='cuda')
    vision.load_state_dict(weights, strict=True, assign=True)
    del weights
    # Non-persistent rotary buffers must also be materialized from the config.
    # Recreate them on CUDA when the empty-weight context left any meta buffers.
    assert all(p.device.type == 'cuda' for p in vision.parameters())
    for module in vision.modules():
        if hasattr(module, 'inv_freq') and module.inv_freq.device.type == 'meta':
            raise RuntimeError('Unmaterialized rotary buffer; use a compatible pinned Transformers version')
    vision.to('cuda').eval().requires_grad_(False)
    images = sorted((args.dataset / 'images').glob('*.png'))
    if args.limit:
        images = images[:args.limit]
    entries = {}
    start = time.monotonic()
    with torch.inference_mode():
        for i, image in enumerate(images, 1):
            assert hashlib.sha256(image.read_bytes()).hexdigest() == image.stem
            target = args.output / (image.stem + '.safetensors')
            if target.exists():
                with safe_open(target, framework='pt') as f:
                    assert f.metadata()['fingerprint'] == fingerprint
                cached = load_file(target)
                grid = cached['image_grid_thw']
                features = cached['features']
            else:
                with Image.open(image) as pil:
                    inputs = processor.image_processor(images=pil.convert('RGB'), return_tensors='pt')
                grid = inputs['image_grid_thw'].to('cuda')
                features = vision(inputs['pixel_values'].to('cuda', torch.bfloat16), grid_thw=grid, return_dict=True).pooler_output
                expected = int(grid.prod(-1).sum() // cfg.vision_config.spatial_merge_size**2)
                assert features.shape == (expected, cfg.text_config.hidden_size)
                # Persist and compare the exact tensor, without lossy quantization.
                save_file({'features': features.cpu().contiguous(), 'image_grid_thw': grid.cpu().contiguous()}, target,
                          metadata={'fingerprint': fingerprint, 'source_sha256': image.stem})
                loaded = load_file(target)
                torch.testing.assert_close(loaded['features'], features.cpu(), rtol=0, atol=0)
            entries[image.stem] = {'file': target.name, 'shape': list(features.shape), 'grid_thw': grid.cpu().tolist()}
            if i % 25 == 0:
                print(f'Cached {i}/{len(images)} images', flush=True)
            manifest = {'fingerprint': fingerprint, 'identity': identity, 'complete': i == len(images), 'entries': entries,
                        'limited_run': args.limit is not None, 'elapsed_seconds': round(time.monotonic()-start,2)}
            temporary = manifest_path.with_suffix('.tmp')
            temporary.write_text(json.dumps(manifest, indent=2))
            temporary.replace(manifest_path)
    print('VISION_CACHE_READY', manifest_path, flush=True)


if __name__ == '__main__':
    main()
