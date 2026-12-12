"""Six CPU workers; each writes its own token file, avoiding tensor IPC/shared-memory pressure."""
import argparse,json,multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def initialize(model,vision,output):
    global PROCESSOR,VISION,OUTPUT
    import torch
    from transformers import AutoProcessor
    torch.set_num_threads(1)
    PROCESSOR=AutoProcessor.from_pretrained(model,local_files_only=True)
    VISION=json.loads(Path(vision).read_text());OUTPUT=Path(output)


def work(row):
    from safetensors.torch import save_file
    from prepare_token_cache import render_and_tokenize
    tensors,grids=render_and_tokenize(PROCESSOR,row,VISION)
    file='tokens/'+row['id'].replace(':','_')+'.safetensors'
    save_file(tensors,OUTPUT/file,metadata={'vision_fingerprint':VISION['fingerprint']})
    return {'id':row['id'],'file':file,'images':row['images'],'grid_thw':grids,'length':tensors['input_ids'].numel(),'metadata':row['metadata']}


def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);args=p.parse_args();r=args.root
    model=r/'models/Qwen3.5-2B';vision=r/'cache/vision/Qwen3.5-2B/manifest.json';out=r/'cache/tokens/Qwen3.5-2B'
    vm=json.loads(vision.read_text());assert vm['complete'] and not vm['limited_run']
    out.mkdir(parents=True,exist_ok=True);(out/'tokens').mkdir(exist_ok=True)
    snapshot=json.loads((model/'verified_snapshot.json').read_text());assert snapshot['revision']==vm['identity']['revision']
    counts={};lengths={};total_tokens={}
    with ProcessPoolExecutor(max_workers=6,mp_context=multiprocessing.get_context('spawn'),initializer=initialize,
                             initargs=(str(model),str(vision),str(out))) as pool:
        for split in ['train','validation','test']:
            ls=[]
            with (r/'data/brickwright_sft_v1_20261122T055453Z'/f'{split}.jsonl').open() as src,(out/f'{split}.jsonl').open('w') as dest:
                for count,row in enumerate(pool.map(work,(json.loads(line) for line in src),chunksize=8),1):
                    dest.write(json.dumps(row)+'\n');ls.append(row['length'])
                    if count%250==0:print('TOKENIZED',split,count,flush=True)
            counts[split]=len(ls);total_tokens[split]=sum(ls);lengths[split]={'min':min(ls),'median':sorted(ls)[len(ls)//2],'max':max(ls)}
    assert counts=={'train':5052,'validation':328,'test':213}
    manifest={'repo':snapshot['repo'],'revision':snapshot['revision'],'vision_fingerprint':vm['fingerprint'],'counts':counts,
              'max_tokens':max(v['max'] for v in lengths.values()),'lengths':lengths,'total_tokens':total_tokens,
              'limited_run':False,'loss_policy':'completion only','truncation':'none','template_token_equivalence_checked':True}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest,indent=2),flush=True)


if __name__=='__main__':main()
