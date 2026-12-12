"""One full epoch, RAM/GPU cached data, calibrated microbatches, completion-only LoRA."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json, math, random, time
from pathlib import Path
import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint
from safetensors.torch import load_file
from transformers import Qwen3_5ForConditionalGeneration
from transformers.modeling_outputs import BaseModelOutputWithPooling
from train_lora import add_language_lora


def write(path, value):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,indent=2,default=str));tmp.replace(path)


class MemoryData:
    def __init__(self, tokens, vision):
        self.rows={s:[json.loads(l) for l in (tokens/f'{s}.jsonl').read_text().splitlines()] for s in ['train','validation']}
        def load(row):
            row['tensors']=load_file(tokens/row['file']);return row
        with ThreadPoolExecutor(max_workers=6) as pool:
            for split in self.rows:self.rows[split]=list(pool.map(load,self.rows[split]))
        manifest=json.loads((vision/'manifest.json').read_text())
        self.features={}
        for sha,entry in manifest['entries'].items():
            self.features[sha]=load_file(vision/entry['file'])['features'].to('cuda',non_blocking=False)
        self.max_length=max(r['length'] for rows in self.rows.values() for r in rows)

    def batch(self,rows,pad):
        length=max(r['length'] for r in rows);size=len(rows)
        ids=torch.full((size,length),pad,dtype=torch.long,pin_memory=True)
        mm=torch.zeros((size,length),dtype=torch.long,pin_memory=True)
        mask=torch.zeros((size,length),dtype=torch.long,pin_memory=True)
        features=[];grids=[];bs=[];positions=[];targets=[]
        for i,row in enumerate(rows):
            t=row['tensors'];n=row['length'];p=int(t['prompt_length'].item())
            ids[i,:n]=t['input_ids'];mm[i,:n]=t['mm_token_type_ids'];mask[i,:n]=1
            bs.extend([i]*(n-p));positions.extend(range(p-1,n-1));targets.append(t['input_ids'][p:].long())
            features.extend(self.features[Path(image).stem] for image in row['images']);grids.extend(row['grid_thw'])
        inputs={'input_ids':ids.to('cuda',non_blocking=True),'attention_mask':mask.to('cuda',non_blocking=True),
                'mm_token_type_ids':mm.to('cuda',non_blocking=True),'use_cache':False}
        if features:
            inputs['mm_encoder_outputs']={'image':BaseModelOutputWithPooling(pooler_output=tuple(features))}
            inputs['image_grid_thw']=torch.tensor(grids,device='cuda')
        selection=(torch.tensor(bs,device='cuda'),torch.tensor(positions,device='cuda'))
        return inputs,selection,torch.cat(targets).to('cuda',non_blocking=True)


def loss_sum(model,batch,head_checkpoint=True):
    inputs,selection,target=batch
    base=model.get_base_model()
    hidden=base.model(**inputs).last_hidden_state[selection]
    loss=hidden.new_zeros((),dtype=torch.float32)
    def project(x,y):return F.cross_entropy(base.lm_head(x).float(),y,reduction='sum')
    for begin in range(0,len(target),256):
        x,y=hidden[begin:begin+256],target[begin:begin+256]
        loss=loss+(checkpoint(project,x,y,use_reentrant=False) if head_checkpoint and torch.is_grad_enabled() else project(x,y))
    return loss,len(target)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();r=args.root;out=args.output;out.mkdir(parents=True,exist_ok=False)
    status=out/'status.json';start=time.monotonic()
    torch.set_num_threads(6);torch.manual_seed(42);random.seed(42)
    assert torch.cuda.is_available() and torch.cuda.is_bf16_supported()
    token_dir=r/'cache/tokens/Qwen3.5-2B';vision_dir=r/'cache/vision/Qwen3.5-2B'
    tm=json.loads((token_dir/'manifest.json').read_text());vm=json.loads((vision_dir/'manifest.json').read_text())
    assert tm['vision_fingerprint']==vm['fingerprint'] and tm['counts']=={'train':5052,'validation':328,'test':213}
    write(status,{'stage':'loading','started_unix':time.time()})
    data=MemoryData(token_dir,vision_dir)
    model=Qwen3_5ForConditionalGeneration.from_pretrained(r/'models/Qwen3.5-2B',local_files_only=True,
        dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa')
    model.config.use_cache=False;model=add_language_lora(model,rank=16,alpha=32,dropout=0.05);model.enable_input_require_grads()
    assert not any(p.requires_grad for n,p in model.named_parameters() if '.visual.' in n)
    from transformers import AutoProcessor
    from PIL import Image
    processor=AutoProcessor.from_pretrained(r/'models/Qwen3.5-2B',local_files_only=True)
    image_row=next(row for row in data.rows['train'] if row['images']);relative=image_row['images'][0]
    model.eval()
    with Image.open(r/'data/brickwright_sft_v1_20261122T055453Z'/relative) as image:
        image_inputs=processor.image_processor(images=image.convert('RGB'),return_tensors='pt')
    with torch.no_grad():
        direct_features=model.get_base_model().get_image_features(image_inputs['pixel_values'].to('cuda',torch.bfloat16),
            image_inputs['image_grid_thw'].to('cuda'),return_dict=True).pooler_output[0]
        torch.testing.assert_close(direct_features,data.features[Path(relative).stem],rtol=0.02,atol=0.02)
    write(out/'real_vision_check.json',{'passed':True,'source':relative,'max_absolute_difference':float((direct_features-data.features[Path(relative).stem]).abs().max())})
    del direct_features,image_inputs,processor
    def forbid_vision(*a,**kw):raise RuntimeError('Training must use cached vision features')
    model.get_base_model().model.visual.forward=forbid_vision
    pad=model.config.text_config.eos_token_id;pad=pad[0] if isinstance(pad,list) else pad
    rows=sorted(data.rows['train'],key=lambda row:row['length'])
    # Check real cached hidden-state gradient path and shifted-label alignment.
    probe=data.batch([rows[0]],pad);model.eval()
    with torch.no_grad():
        actual,n=loss_sum(model,probe,False)
        inp,sel,target=probe
        conventional=model(**inp,logits_to_keep=sel[1]).logits
        reference=F.cross_entropy(conventional.float().reshape(-1,conventional.shape[-1]),target,reduction='sum')
        torch.testing.assert_close(actual,reference,rtol=3e-3,atol=0.5)
    del probe,conventional,actual,reference
    check_rows=[rows[0],next(row for row in rows if row['images'])]
    with torch.no_grad():
        batched,_=loss_sum(model,data.batch(check_rows,pad),False)
        separate=sum(loss_sum(model,data.batch([row],pad),False)[0] for row in check_rows)
        torch.testing.assert_close(batched,separate,rtol=3e-3,atol=0.5)
    write(out/'batch_loss_check.json',{'passed':True,'batched_loss_sum':float(batched),'separate_loss_sum':float(separate)})
    del batched,separate
    calibration=[];best={}
    write(status,{'stage':'calibrating','candidates':[1,2,4,8]})
    for ckpt in [False,True]:
        if ckpt:model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        else:model.gradient_checkpointing_disable()
        for b in [1,2,4,8]:
            sample=rows[len(rows)//2:len(rows)//2+b]
            model.train();batch=None
            try:
                batch=data.batch(sample,pad)
                # First pass warms kernels; timing uses a second identical pass.
                for trial in range(2):
                    model.zero_grad(set_to_none=True);torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();t=time.monotonic()
                    value,n=loss_sum(model,batch);(value/n).backward();torch.cuda.synchronize()
                    seconds=time.monotonic()-t;peak=torch.cuda.max_memory_allocated()/2**30
                result={'batch':b,'checkpointing':ckpt,'seconds':seconds,'peak_gib':peak,
                        'tokens_per_second':sum(x['length'] for x in sample)/seconds}
                calibration.append(result);write(out/'calibration.json',calibration)
                print('CALIBRATION',json.dumps(result),flush=True)
                if peak<=72 and (not best or result['tokens_per_second']>best['tokens_per_second']):best=result
            except torch.cuda.OutOfMemoryError:
                calibration.append({'batch':b,'checkpointing':ckpt,'oom':True});write(out/'calibration.json',calibration)
            finally:
                model.zero_grad(set_to_none=True);batch=None;value=None;torch.cuda.empty_cache()
    assert best,'No safe microbatch configuration'
    # Longest inputs are separately measured; checkpointing is enabled if needed.
    ckpt=best['checkpointing'];micro=best['batch']
    token_budget=micro*rows[len(rows)//2]['length']
    if ckpt:model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
    else:model.gradient_checkpointing_disable()
    optimizer=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=2e-4,fused=True)
    groups=[rows[i:i+16] for i in range(0,len(rows),16)];random.Random(42).shuffle(groups)
    config={'model':'Qwen3.5-2B','epoch':1,'effective_batch':16,'chosen_microbatch':micro,'checkpointing':ckpt,
            'lr':2e-4,'warmup_ratio':0.03,'rank':16,'alpha':32,'dropout':0.05,'train_rows':len(rows),
            'validation_rows':len(data.rows['validation']),'excluded_rows':0,'max_tokens':data.max_length,
            'vision_fingerprint':vm['fingerprint'],'loss':'completion token mean within effective batch'}
    write(out/'run_config.json',config);model.train();train_start=time.monotonic();seen=0;seen_tokens=0
    torch.manual_seed(42)
    for step,group in enumerate(groups):
        micro=max(b for b in [1,2,4,8] if b<=best['batch'] and (b==1 or b*max(x['length'] for x in group)<=token_budget))
        ckpt=best['checkpointing']
        if ckpt:model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
        else:model.gradient_checkpointing_disable()
        torch.cuda.reset_peak_memory_stats()
        completed=False
        while not completed:
            optimizer.zero_grad(set_to_none=True);total_target=sum(x['length']-int(x['tensors']['prompt_length']) for x in group)
            loss_value=0.0;batch=None
            try:
                for offset in range(0,len(group),micro):
                    batch=data.batch(group[offset:offset+micro],pad)
                    value,n=loss_sum(model,batch);(value/total_target).backward();loss_value+=float(value.detach())/total_target
                    del batch,value;batch=None
                completed=True
            except torch.cuda.OutOfMemoryError:
                batch=None;optimizer.zero_grad(set_to_none=True);torch.cuda.empty_cache()
                if micro>1:micro//=2
                elif not ckpt:
                    ckpt=True;model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
                else:raise
                print('RETRY_EFFECTIVE_BATCH',step,'microbatch',micro,'checkpointing',ckpt,flush=True)
        warmup=max(1,math.ceil(len(groups)*0.03));scale=min((step+1)/warmup,max(0,(len(groups)-step)/(len(groups)-warmup)))
        for pg in optimizer.param_groups:pg['lr']=2e-4*scale
        torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad],1.0,error_if_nonfinite=True);optimizer.step()
        seen+=len(group);seen_tokens+=sum(x['length'] for x in group);elapsed=time.monotonic()-train_start
        report={'stage':'training','step':step+1,'total_steps':len(groups),'samples':seen,'total_samples':len(rows),
            'loss':loss_value,'microbatch':micro,'checkpointing':ckpt,'tokens_per_second':seen_tokens/elapsed,
            'elapsed_seconds':elapsed,'eta_seconds':elapsed/(step+1)*(len(groups)-step-1),'peak_gib':torch.cuda.max_memory_allocated()/2**30}
        write(status,report)
        with (out/'metrics.jsonl').open('a') as f:f.write(json.dumps(report)+'\n')
        print('TRAIN',json.dumps(report),flush=True)
        if (step+1)%25==0 or step+1==len(groups):
            checkpoint_dir=out/f'checkpoint-{step+1}';model.save_pretrained(checkpoint_dir)
            torch.save({'optimizer':optimizer.state_dict(),'step':step+1,'groups':[[x['id'] for x in g] for g in groups],
                        'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state_all(),'config':config},checkpoint_dir/'training_state.pt')
    assert seen==5052
    model.save_pretrained(out/'adapter');write(status,{'stage':'validating','training_samples':seen})
    model.eval();validation_loss=0.0;validation_tokens=0
    with torch.no_grad():
        for row in data.rows['validation']:
            value,n=loss_sum(model,data.batch([row],pad),False);validation_loss+=float(value);validation_tokens+=n
    write(out/'validation.json',{'samples':328,'loss':validation_loss/validation_tokens,'completion_tokens':validation_tokens})
    write(status,{'stage':'complete','training_samples':seen,'validation_samples':328,'test_samples_used':0,
        'validation_loss':validation_loss/validation_tokens,'elapsed_seconds':time.monotonic()-start,'adapter':str(out/'adapter')})
    print('TRAINING_COMPLETE',flush=True)


if __name__=='__main__':main()
