"""Single-GPU LoRA using pretokenized turns and frozen, cached visual features."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from safetensors.torch import load_file
from transformers import Qwen3_5ForConditionalGeneration, Trainer, TrainingArguments
from transformers.modeling_outputs import BaseModelOutputWithPooling

TARGET_SUFFIXES = {'q_proj','k_proj','v_proj','o_proj','in_proj_qkv','in_proj_z','in_proj_b','in_proj_a','out_proj','gate_proj','up_proj','down_proj'}


def add_language_lora(model, rank=16, alpha=32, dropout=0.05):
    targets = [name for name,module in model.named_modules() if name.startswith('model.language_model.')
               and isinstance(module, torch.nn.Linear) and name.rsplit('.',1)[-1] in TARGET_SUFFIXES]
    assert targets, 'No language LoRA target modules found'
    model = get_peft_model(model, LoraConfig(r=rank,lora_alpha=alpha,lora_dropout=dropout,target_modules=targets,
                                            task_type='CAUSAL_LM',bias='none'))
    assert not any(p.requires_grad for name,p in model.named_parameters() if '.visual.' in name), 'Visual LoRA is forbidden with a fixed feature cache'
    return model


class CachedTurns(torch.utils.data.Dataset):
    def __init__(self, token_cache, vision_cache, split, max_length):
        self.root, self.vision = token_cache, vision_cache
        all_rows = [json.loads(line) for line in (token_cache / f'{split}.jsonl').read_text().splitlines()]
        self.rows = [row for row in all_rows if row['length'] <= max_length]
        self.excluded = len(all_rows) - len(self.rows)
        assert self.rows, f'No {split} samples fit max_length; inspect token lengths, do not silently truncate.'

    def __len__(self):
        return len(self.rows)

    @lru_cache(maxsize=8)
    def image(self, sha):
        return load_file(self.vision / (sha + '.safetensors'))

    def __getitem__(self, index):
        row = self.rows[index]
        tokens = load_file(self.root / row['file'])
        result = {'input_ids': tokens['input_ids'].long().unsqueeze(0),
                  'mm_token_type_ids': tokens['mm_token_type_ids'].long().unsqueeze(0),
                  'prompt_length': int(tokens['prompt_length'].item())}
        if row['images']:
            images = [self.image(Path(p).stem) for p in row['images']]
            result['cached_image_features'] = [i['features'] for i in images]
            result['image_grid_thw'] = torch.cat([i['image_grid_thw'] for i in images],dim=0)
        return result


def collate_one(rows):
    assert len(rows) == 1, 'This collator intentionally supports batch size 1; use gradient accumulation.'
    return rows[0]


class CompletionTrainer(Trainer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.model_accepts_loss_kwargs = False

    def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
        inputs = dict(inputs)
        boundary = inputs.pop('prompt_length')
        features = inputs.pop('cached_image_features', None)
        if features is not None:
            inputs['mm_encoder_outputs'] = {'image': BaseModelOutputWithPooling(pooler_output=tuple(features))}
        ids = inputs['input_ids']
        # Only project the hidden states that predict completion tokens, avoiding
        # vocabulary-sized logits for the long unsupervised history.
        positions = torch.arange(boundary-1, ids.shape[1]-1, device=ids.device)
        target = ids[:, boundary:]
        output = model(**inputs, use_cache=False, logits_to_keep=positions)
        loss = torch.nn.functional.cross_entropy(output.logits.float().reshape(-1,output.logits.shape[-1]),target.reshape(-1))
        return (loss, {'loss':loss}) if return_outputs else loss


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-dir',type=Path,required=True)
    parser.add_argument('--token-cache',type=Path,required=True)
    parser.add_argument('--vision-cache',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--max-length',type=int,default=65536)
    parser.add_argument('--max-steps',type=int,default=50)
    parser.add_argument('--epochs',type=float,default=1)
    parser.add_argument('--gradient-accumulation',type=int,default=16)
    parser.add_argument('--learning-rate',type=float,default=2e-4)
    parser.add_argument('--rank',type=int,default=16)
    parser.add_argument('--resume',type=str)
    parser.add_argument('--skip-eval',action='store_true')
    args = parser.parse_args()
    if not torch.cuda.is_available():
        raise SystemExit('CUDA GPU required; no full-model training in the CPU-only session.')
    if not torch.cuda.is_bf16_supported():
        raise SystemExit('BF16 GPU required by this configuration.')
    torch.set_num_threads(4)
    token_manifest=json.loads((args.token_cache/'manifest.json').read_text())
    vision_manifest=json.loads((args.vision_cache/'manifest.json').read_text())
    snapshot=json.loads((args.model_dir/'verified_snapshot.json').read_text())
    assert token_manifest['vision_fingerprint'] == vision_manifest['fingerprint']
    assert snapshot['revision'] == token_manifest['revision']
    assert vision_manifest['complete'] and not vision_manifest['limited_run']
    assert not token_manifest['limited_run'], 'Do not train on a limited preprocessing smoke export'
    train=CachedTurns(args.token_cache,args.vision_cache,'train',args.max_length)
    validation=CachedTurns(args.token_cache,args.vision_cache,'validation',args.max_length)
    args.output.mkdir(parents=True,exist_ok=bool(args.resume))
    manifest={'arguments':vars(args),'train_rows':len(train),'validation_rows':len(validation),
              'excluded_long_train':train.excluded,'excluded_long_validation':validation.excluded,
              'model_revision':snapshot['revision'],'vision_fingerprint':vision_manifest['fingerprint']}
    config_name = 'resume_config.json' if args.resume else 'run_config.json'
    (args.output/config_name).write_text(json.dumps(manifest,default=str,indent=2))
    model=Qwen3_5ForConditionalGeneration.from_pretrained(args.model_dir,local_files_only=True,dtype=torch.bfloat16,
                                                         device_map={'':'cuda:0'},attn_implementation='sdpa')
    model.config.use_cache=False
    model=add_language_lora(model,args.rank,2*args.rank)
    model.enable_input_require_grads()
    model.print_trainable_parameters()
    settings=TrainingArguments(output_dir=str(args.output),per_device_train_batch_size=1,per_device_eval_batch_size=1,
        gradient_accumulation_steps=args.gradient_accumulation,learning_rate=args.learning_rate,
        max_steps=args.max_steps,num_train_epochs=args.epochs,bf16=True,gradient_checkpointing=True,
        gradient_checkpointing_kwargs={'use_reentrant':False},logging_steps=1,save_steps=50,save_total_limit=2,
        dataloader_num_workers=0,dataloader_pin_memory=False,remove_unused_columns=False,prediction_loss_only=True,
        report_to='none',seed=42,optim='adamw_torch')
    trainer=CompletionTrainer(model=model,args=settings,train_dataset=train,eval_dataset=validation,data_collator=collate_one)
    trainer.train(resume_from_checkpoint=args.resume)
    model.save_pretrained(args.output/'adapter')
    trainer.save_state()
    if not args.skip_eval:
        trainer.save_metrics('validation',trainer.evaluate())


if __name__=='__main__':
    main()
