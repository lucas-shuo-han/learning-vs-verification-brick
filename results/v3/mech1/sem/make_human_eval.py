"""Build self-contained human blind-eval package: human_eval/ (form.html + img/ + PROTOCOL.md). Key stays in sem/human_eval_KEY.json."""
import json, random, shutil, hashlib
from pathlib import Path
H = Path(__file__).resolve().parent; O = H / 'human_eval'
key = json.load(open(H / 'KEY_DO_NOT_SHOW.json')); items = {i['id']: i for i in json.load(open(H / 'blind/items.json'))}
cats = json.load(open(H / 'blind/categories.json'))['categories']
rng = random.Random(42)
sids = sorted({k['sid'] for k in key.values()}); pick = rng.sample(sids, 16)
by = {(k['sid'], k['arm']): i for i, k in key.items()}
sel = [by[(s, a)] for s in pick for a in ['H', 'S', 'G6', 'SG', 'REF']]
ctl = []
for i in rng.sample(sel, 8):
    nid = hashlib.sha256(('hctl' + i).encode()).hexdigest()[:10]
    ctl.append({'id': nid, 'src': i, 'caption': items[i]['mismatch_caption']})
lst = [{'id': i, 'caption': items[i]['caption']} for i in sel] + [{'id': c['id'], 'caption': c['caption']} for c in ctl]
rng.shuffle(lst)
if O.exists(): shutil.rmtree(O)
(O / 'img').mkdir(parents=True)
src = {c['id']: c['src'] for c in ctl}
for x in lst:
    shutil.copy(H / 'blind/img' / f"{src.get(x['id'], x['id'])}.jpg", O / 'img' / f"{x['id']}.jpg")
json.dump({'items': {i: key[i] for i in sel}, 'controls': ctl}, open(H / 'human_eval_KEY.json', 'w'), indent=0)
opts = ''.join(f'<option>{c}</option>' for c in cats)
cards = []
for n, x in enumerate(lst, 1):
    sc = lambda d: ''.join(f'<label><input type=radio name="{x["id"]}_{d}" value={v}>{v}</label>' for v in range(1, 6))
    cards.append(f'''<div class=card id="{x['id']}"><div class=hd>{n}/{len(lst)} · {x['id']}</div><img src="img/{x['id']}.jpg">
<div class=q><b>Step 1 (cover the caption first)</b> category: <select name="{x['id']}_cls"><option value=""></option>{opts}<option>none/unclear</option></select></div>
<details><summary>Step 2: show caption</summary><p class=cap>“{x['caption']}”</p>
<div class=q>Recognisable as the described object: {sc('rec')}</div>
<div class=q>Key parts present: {sc('com')}</div>
<div class=q>Matches description overall: {sc('ali')}</div>
<div class=q>Is it one connected object? <label><input type=radio name="{x['id']}_one" value=1>yes</label><label><input type=radio name="{x['id']}_one" value=0>no / fragmented</label></div></details></div>''')
html = f'''<!DOCTYPE html><html><head><meta charset=utf-8><title>Brick structure blind evaluation</title><style>
body{{font-family:system-ui,sans-serif;max-width:880px;margin:24px auto;color:#191919;padding:0 12px}}.card{{border:1px solid #ddd;border-radius:8px;padding:12px;margin:16px 0}}
img{{width:100%;max-width:620px;display:block}}.hd{{color:#666;font-size:12px}}.q{{margin:6px 0}}label{{margin-right:10px}}.cap{{font-size:15px;background:#f5f5f5;padding:6px}}
button{{font-size:16px;padding:8px 16px}}</style></head><body>
<h2>Blind evaluation of brick structures ({len(lst)} items)</h2>
<p>Each image shows four views of one object built from bricks. <b>Colours are random and mean nothing.</b> Judge shape only. Do not give higher scores for bigger or more detailed objects.</p>
<p>For every item: first choose the category <i>before</i> opening the caption, then open the caption and give three 1–5 scores. 1 = not at all, 3 = partly, 5 = clearly. Progress saves in this browser automatically. Press “Download CSV” at the end and send back the file.</p>
<p>Rater name/initials: <input id=rater></p>
{''.join(cards)}
<button onclick="dl()">Download CSV</button>
<script>
const F=document.querySelectorAll('input,select');
F.forEach(e=>{{const k='he_'+e.name+(e.type=='radio'?'_'+e.value:'')||e.id;const s=localStorage.getItem(k);
if(e.type=='radio'){{if(s=='1')e.checked=true}}else if(s!==null)e.value=s;
e.addEventListener('change',()=>{{if(e.type=='radio'){{document.querySelectorAll(`input[name="${{e.name}}"]`).forEach(o=>localStorage.setItem('he_'+o.name+'_'+o.value,o.checked?'1':'0'))}}else localStorage.setItem(k,e.value)}})}});
function dl(){{const ids=[...document.querySelectorAll('.card')].map(c=>c.id);let t='rater,id,cls,rec,com,ali,one\\n';
const g=n=>{{const e=document.querySelector(`[name="${{n}}"]:checked`)||document.querySelector(`select[name="${{n}}"]`);return e?e.value:''}};
ids.forEach(i=>t+=[document.getElementById('rater').value,i,g(i+'_cls'),g(i+'_rec'),g(i+'_com'),g(i+'_ali'),g(i+'_one')].join(',')+'\\n');
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{{type:'text/csv'}}));a.download='human_eval_'+(document.getElementById('rater').value||'rater')+'.csv';a.click()}}
</script></body></html>'''
(O / 'form.html').write_text(html, encoding='utf-8')
(O / 'PROTOCOL.md').write_text(f'''# Human blind evaluation protocol

- {len(lst)} items: 16 randomly chosen test prompts x 5 sources, plus 8 hidden controls that pair an image with a caption from another category. Order is shuffled; source names, brick counts and physics verdicts are hidden.
- Two raters work independently. Do not discuss items until both CSVs are returned.
- Open form.html in a browser (img/ must sit next to it). About 30-40 minutes.
- Step 1 category is chosen before reading the caption. Step 2 gives 1-5 for recognisability, key parts, overall match, and a yes/no for "one connected object".
- Analysis (by the project, after unblinding): inter-rater weighted kappa; agreement of each rater with the machine reviewers; correct-vs-mismatched control separation; per-source means. The key is not in this folder.
''', encoding='utf-8')
print(len(lst))
