"""Two disjoint trajectory-length cohorts, shuffled decisions, one epoch each; no evaluation."""
import argparse,json,math,random,time,signal,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import torch
from safetensors.torch import load_file
from transformers import Qwen3_5ForConditionalGeneration
from peft import set_peft_model_state_dict
from train_epoch_2b import MemoryData,loss_sum,write
from train_lora import add_language_lora
from select_curriculum import select


class StageData(MemoryData):
    def __init__(self,root,cohorts):
        self.rows=cohorts['train'];tokens=root/'cache/tokens/Qwen3.5-2B';vision=root/'cache/vision/Qwen3.5-2B'
        def load_row(row):row['tensors']=load_file(tokens/row['file']);return row
        with ThreadPoolExecutor(max_workers=6) as pool:
            for group in self.rows:self.rows[group]=list(pool.map(load_row,self.rows[group]))
            shas=sorted({Path(image).stem for rows in self.rows.values() for row in rows for image in row['images']})
            def load_image(sha):return sha,load_file(vision/(sha+'.safetensors'))['features'].pin_memory()
            cpu_features=dict(pool.map(load_image,shas))
        self.features={sha:t.to('cuda',non_blocking=True) for sha,t in cpu_features.items()}
        torch.cuda.synchronize()
        self.max_length=max(row['length'] for rows in self.rows.values() for row in rows)


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--resume',type=Path);p.add_argument('--policy',type=Path)
    args=p.parse_args();r=args.root;out=args.output
    policy=json.loads(args.policy.read_text()) if args.policy else {}
    events={'save':False,'stop':False}
    signal.signal(signal.SIGUSR1,lambda *_:events.update(save=True))
    signal.signal(signal.SIGUSR2,lambda *_:events.update(stop=True))
    signal.signal(signal.SIGTERM,lambda *_:events.update(stop=True))
    def should_stop():return events['stop'] or time.time()>=policy.get('stop_training_unix',float('inf'))
    out.mkdir(parents=True,exist_ok=bool(args.resume));status=out/'status.json';torch.set_num_threads(6);torch.manual_seed(42)
    cohorts,manifest=select(r);write(out/'cohorts.json',manifest)
    write(status,{'stage':'loading','train_samples':4317,'validation_executed':False,'test_executed':False})
    data=StageData(r,cohorts)
    model=Qwen3_5ForConditionalGeneration.from_pretrained(r/'models/Qwen3.5-2B',local_files_only=True,
        dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa')
    model.config.use_cache=False;model=add_language_lora(model,16,32,0.05);model.enable_input_require_grads()
    assert not any(p.requires_grad for name,p in model.named_parameters() if '.visual.' in name)
    def forbid(*a,**k):raise RuntimeError('Vision must remain frozen and cached during training')
    model.get_base_model().model.visual.forward=forbid
    pad=model.config.text_config.eos_token_id;pad=pad[0] if isinstance(pad,list) else pad
    resume=torch.load(args.resume/'training_state.pt',map_location='cpu',weights_only=False) if args.resume else None
    calibration=[];best={}
    if resume:best=resume['calibration_choice']
    else:
        write(status,{'stage':'calibrating','groups':['le15','16to30'],'candidate_batches':[1,2,4,8]})
        # Representative shapes from both cohorts; retain a profile per cohort.
        profiles={}
        for name in ['le15','16to30']:
            sorted_rows=sorted(data.rows[name],key=lambda row:row['length']);mid=len(sorted_rows)//2
            profile={}
            for ckpt in [False,True]:
                if ckpt:model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
                else:model.gradient_checkpointing_disable()
                for b in [1,2,4,8]:
                    batch=None;value=None;model.train()
                    try:
                        batch=data.batch(sorted_rows[mid:mid+b],pad)
                        for trial in range(2):
                            model.zero_grad(set_to_none=True);torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();t=time.monotonic()
                            value,n=loss_sum(model,batch)
                            assert torch.isfinite(value),'Nonfinite calibration loss'
                            (value/n).backward();torch.cuda.synchronize()
                            seconds=time.monotonic()-t;peak=torch.cuda.max_memory_allocated()/2**30
                        result={'group':name,'batch':b,'checkpointing':ckpt,'seconds':seconds,'peak_gib':peak,
                                'tokens_per_second':sum(row['length'] for row in sorted_rows[mid:mid+b])/seconds,
                                'token_budget':b*sorted_rows[mid]['length']}
                        calibration.append(result);print('CALIBRATION',json.dumps(result),flush=True)
                        if peak<=72 and (not profile or result['tokens_per_second']>profile['tokens_per_second']):profile=result
                    except torch.cuda.OutOfMemoryError:
                        calibration.append({'group':name,'batch':b,'checkpointing':ckpt,'oom':True})
                    finally:
                        model.zero_grad(set_to_none=True);value=None;batch=None;torch.cuda.empty_cache()
                    write(out/'calibration.json',calibration)
            assert profile,'No safe GPU configuration for '+name
            profiles[name]=profile
        best=profiles;write(out/'calibration_choice.json',best)
    optimizer=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=2e-4,fused=True)
    orders={}
    for i,name in enumerate(['le15','16to30']):
        rows=list(data.rows[name]);random.Random(42+i).shuffle(rows);orders[name]=rows
        write(out/(name+'_sample_order.json'),[row['id'] for row in rows])
    config={'groups':manifest['summary']['train'],'effective_batch':16,'epochs_per_group':1,'rank':16,'alpha':32,
            'dropout':0.05,'lr':2e-4,'warmup_ratio':0.03,'shuffle_seeds':[42,43],'evaluation':False,
            'truncation':'none','calibration_choice':best,'overnight_policy':policy,
            'trainable_parameters':sum(p.numel() for p in model.parameters() if p.requires_grad),
            'total_parameters':sum(p.numel() for p in model.parameters())}
    write(out/'run_config.json',config)
    step=0;seen=0;train_seconds=0.;tokens_seen=0;resume_stage=0;resume_group=0
    if resume:
        assert resume['orders']=={name:[row['id'] for row in rows] for name,rows in orders.items()},'Resume data/order mismatch'
        set_peft_model_state_dict(model,load_file(args.resume/'adapter_model.safetensors'))
        optimizer.load_state_dict(resume['optimizer']);step=resume['step'];seen=resume['samples'];tokens_seen=resume['tokens_seen']
        train_seconds=resume['train_seconds'];resume_stage=resume['stage_index'];resume_group=resume['next_group']
        torch.set_rng_state(resume['torch_rng']);torch.cuda.set_rng_state_all(resume['cuda_rng'])
    else:torch.manual_seed(42)
    total_steps=sum(math.ceil(len(rows)/16) for rows in orders.values());warmup=math.ceil(total_steps*0.03)
    start=time.monotonic();last_save=time.monotonic()
    def save_checkpoint(path,stage_index,next_group):
        nonlocal last_save
        path.mkdir(parents=True,exist_ok=True)
        (path/'checkpoint_complete.json').unlink(missing_ok=True)
        model.save_pretrained(path)
        torch.save({'optimizer':optimizer.state_dict(),'step':step,'samples':seen,'tokens_seen':tokens_seen,
                    'train_seconds':train_seconds+time.monotonic()-start,'stage_index':stage_index,'next_group':next_group,
                    'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state_all(),'calibration_choice':best,
                    'orders':{name:[row['id'] for row in rows] for name,rows in orders.items()},
                    'policy':policy,'saved_unix':time.time()},path/'training_state.pt')
        for file in path.iterdir():
            if file.is_file():
                with file.open('rb') as f:os.fsync(f.fileno())
        write(path/'checkpoint_complete.json',{'complete':True,'step':step,'samples':seen})
        with (path/'checkpoint_complete.json').open('rb') as f:os.fsync(f.fileno())
        last_save=time.monotonic();events['save']=False
        print('CHECKPOINT_SAVED',str(path),step,seen,flush=True)
    def stop_safely(stage_index,next_group,discarded=0):
        optimizer.zero_grad(set_to_none=True)
        saved=out/'checkpoint_before_shutdown';save_checkpoint(saved,stage_index,next_group)
        write(status,{'stage':'paused_before_shutdown','samples':seen,'step':step,'group_index':stage_index,
                      'checkpoint':str(saved),'discarded_partial_microbatches':discarded,
                      'validation_executed':False,'test_executed':False,'saved_unix':time.time()})
    for stage_index,name in enumerate(['le15','16to30']):
        if stage_index<resume_stage:continue
        rows=orders[name];groups=[rows[i:i+16] for i in range(0,len(rows),16)];profile=best[name]
        for group_index,group in enumerate(groups):
            if stage_index==resume_stage and group_index<resume_group:continue
            if should_stop():stop_safely(stage_index,group_index);return
            ckpt=profile['checkpointing'];micro=max(b for b in [1,2,4,8] if b<=profile['batch'] and (b==1 or b*max(row['length'] for row in group)<=profile['token_budget']))
            if ckpt:model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
            else:model.gradient_checkpointing_disable()
            completed=False;model.train();torch.cuda.reset_peak_memory_stats()
            while not completed:
                optimizer.zero_grad(set_to_none=True);target_count=sum(row['length']-int(row['tensors']['prompt_length']) for row in group)
                loss_value=0.;batch=None;value=None
                try:
                    for offset in range(0,len(group),micro):
                        batch=data.batch(group[offset:offset+micro],pad);value,n=loss_sum(model,batch)
                        (value/target_count).backward();loss_value+=float(value.detach())/target_count
                        batch=None;value=None
                        if should_stop():stop_safely(stage_index,group_index,offset//micro+1);return
                    completed=True
                except torch.cuda.OutOfMemoryError:
                    batch=None;value=None;optimizer.zero_grad(set_to_none=True);torch.cuda.empty_cache()
                    if micro>1:micro//=2
                    elif not ckpt:ckpt=True;model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
                    else:raise
                    print('OOM_RETRY',name,group_index,micro,ckpt,flush=True)
            scale=min((step+1)/warmup,max(0,(total_steps-step)/(total_steps-warmup)))
            for pg in optimizer.param_groups:pg['lr']=2e-4*scale
            grad_norm=float(torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad],1.,error_if_nonfinite=True));optimizer.step()
            step+=1;seen+=len(group);tokens_seen+=sum(row['length'] for row in group)
            elapsed=train_seconds+time.monotonic()-start
            report={'stage':'training','group':name,'group_samples':min((group_index+1)*16,len(rows)),
                    'group_total':len(rows),'step':step,'total_steps':total_steps,'samples':seen,'total_samples':4317,
                    'loss':loss_value,'microbatch':micro,'checkpointing':ckpt,'tokens_per_second':tokens_seen/elapsed,
                    'elapsed_seconds':elapsed,'eta_seconds':elapsed/step*(total_steps-step),'peak_gib':torch.cuda.max_memory_allocated()/2**30,
                    'learning_rate':optimizer.param_groups[0]['lr'],'gradient_norm':grad_norm,'wall_time_unix':time.time()}
            write(status,report)
            with (out/'metrics.jsonl').open('a') as f:f.write(json.dumps(report)+'\n')
            print('TRAIN',json.dumps(report),flush=True)
            if step%25==0 or events['save'] or time.monotonic()-last_save>=policy.get('checkpoint_interval_seconds',600):
                save_checkpoint(out/f'checkpoint-step-{step}',stage_index,group_index+1)
        boundary=out/('checkpoint_after_'+name);save_checkpoint(boundary,stage_index+1,0)
        print('GROUP_COMPLETE',name,str(boundary),flush=True)
    assert seen==4317
    model.save_pretrained(out/'adapter_final')
    write(status,{'stage':'complete','samples':seen,'groups_complete':['le15','16to30'],
                  'validation_executed':False,'test_executed':False,'adapter':str(out/'adapter_final')})
    print('CURRICULUM_TRAINING_COMPLETE',flush=True)


if __name__=='__main__':main()
