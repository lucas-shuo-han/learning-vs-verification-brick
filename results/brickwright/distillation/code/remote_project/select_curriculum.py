"""Select disjoint work-level <=15 and 16-30 cohorts; prepare but do not run held-out sets."""
import argparse,json
from collections import Counter
from pathlib import Path


def select(root):
    data=root/'data/brickwright_sft_v1_20261122T055453Z'
    tokens=root/'cache/tokens/Qwen3.5-2B'
    out=root/'data/curriculum_le15_16to30_v1';out.mkdir(parents=True,exist_ok=True)
    provenance={p.stem:json.loads(p.read_text()) for p in (data/'provenance').glob('*.json')}
    cohorts={};objects={s:set() for s in ['train','validation','test']};summary={}
    for split in objects:
        cohorts[split]={'le15':[],'16to30':[]}
        for line in (tokens/f'{split}.jsonl').read_text().splitlines():
            row=json.loads(line);meta=row['metadata'];source=provenance[meta['sample_id']]
            assert source['sample']['object_id']==meta['object_id']
            turns=source['turns']
            if turns>30:continue
            group='le15' if turns<=15 else '16to30'
            row['total_trajectory_turns']=turns;row['curriculum_group']=group
            cohorts[split][group].append(row);objects[split].add(meta['object_id'])
        summary[split]={}
        for group,rows in cohorts[split].items():
            (out/f'{group}_{split}.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in rows))
            summary[split][group]={'works':len({row['metadata']['object_id'] for row in rows}),'samples':len(rows),
                                   'tokens':sum(row['length'] for row in rows)}
    assert not objects['train']&objects['validation'] and not objects['train']&objects['test'] and not objects['validation']&objects['test']
    assert [summary['train'][g]['samples'] for g in ['le15','16to30']]==[876,3441]
    manifest={'groups':['le15','16to30'],'thresholds':'total trajectory turns <=15, then 16-30, disjoint',
              'shuffle':'all independent decision samples within each train group; seeds 42 and 43',
              'summary':summary,'validation_executed':False,'test_executed':False,'object_split_isolation_checked':True}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return cohorts,manifest


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);args=p.parse_args()
    _,manifest=select(args.root);print(json.dumps(manifest,indent=2))
