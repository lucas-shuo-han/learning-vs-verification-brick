"""Build blinded semantic-eval set: 60 prompts x {H,S,G6,SG,REF}. Item IDs are random; key kept in sem/KEY_DO_NOT_SHOW.json.
Reviewers only see: item id, caption, 4-view render (768px jpg). No arm, brick count, verdict."""
import json, random, hashlib
from pathlib import Path
from PIL import Image
H = Path(__file__).resolve().parent; M = H.parent
R = [json.loads(l) for l in open(M/'main_final.jsonl', encoding='utf-8')]
rng = random.Random(20261203)
ARMS = ['H','S','G6','SG','REF']
items, key = [], {}
cats = sorted({r['label'] for r in R})
for r in R:
    sid = r['structure_id']
    other = [x for x in R if x['label'] != r['label']]
    mm = rng.choice(other)['caption']  # mismatch-control caption from a different category
    for a in ARMS:
        iid = hashlib.sha256(f'{sid}|{a}|blind-salt-7731'.encode()).hexdigest()[:10]
        key[iid] = {'sid': sid, 'arm': a, 'label': r['label']}
        items.append({'id': iid, 'caption': r['caption'], 'mismatch_caption': mm})
rng.shuffle(items)
out = H/'blind'/'img'; out.mkdir(parents=True, exist_ok=True)
for it in items:
    k = key[it['id']]
    Image.open(M/'img'/f"{k['sid']}__{k['arm']}.png").convert('RGB').resize((768,768), Image.LANCZOS).save(out/f"{it['id']}.jpg", quality=90)
json.dump(items, open(H/'blind'/'items.json','w'), indent=0)
json.dump({'categories': cats}, open(H/'blind'/'categories.json','w'))
json.dump(key, open(H/'KEY_DO_NOT_SHOW.json','w'), indent=0)
print(len(items), len(cats))
