import json, os, re, glob, subprocess, sys, time
subprocess.run([sys.executable,'-m','pip','install','-q','qwen-vl-utils'],check=False)
import torch
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration
D = glob.glob('/kaggle/input/**/items.json', recursive=True)[0].rsplit('/',1)[0]
items = json.load(open(f'{D}/items.json')); cats = json.load(open(f'{D}/categories.json'))['categories']
MID = 'Qwen/Qwen2.5-VL-7B-Instruct'
model = Qwen2_5_VLForConditionalGeneration.from_pretrained(MID, torch_dtype=torch.float16, device_map='auto').eval()
proc = AutoProcessor.from_pretrained(MID, min_pixels=256*28*28, max_pixels=768*768)
from PIL import Image
RUB = ("The image shows four rendered views of one object built from toy bricks (each brick has a random color; colors carry no meaning).\n"
 "Target description: \"{cap}\"\n"
 "Rate the built object on three separate 1-5 scales. Judge shape only. Do NOT reward size or number of bricks; a small but clearly shaped object can score 5, a large shapeless mass scores low.\n"
 "recognizability: 1 = cannot tell what object it is; 3 = plausibly the target category but ambiguous; 5 = clearly the target category.\n"
 "completeness: 1 = key parts of this object type missing (e.g. a chair without seat or back); 3 = some key parts missing or malformed; 5 = all key parts present.\n"
 "alignment: 1 = does not match the description; 3 = partly matches; 5 = matches the description well.\n"
 "Answer with only JSON: {{\"recognizability\": n, \"completeness\": n, \"alignment\": n}}")
CLS = ("The image shows four rendered views of one object built from toy bricks (colors are random and meaningless). "
 "Which one of these categories is it most likely? " + ", ".join(cats) + ". Answer with only the single category word.")
def ask(img, text, n=40):
    msgs=[{'role':'user','content':[{'type':'image','image':img},{'type':'text','text':text}]}]
    t = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    x = proc(text=[t], images=[img], return_tensors='pt').to(model.device)
    with torch.no_grad(): o = model.generate(**x, max_new_tokens=n, do_sample=False)
    return proc.batch_decode(o[:, x.input_ids.shape[1]:], skip_special_tokens=True)[0].strip()
def js(s):
    m = re.search(r'\{.*\}', s, re.S)
    try: return json.loads(m.group(0))
    except Exception: return None
out = open('/kaggle/working/sem_qwen.jsonl','w'); t0=time.time()
for i,it in enumerate(items):
    img = Image.open(f"{D}/img/{it['id']}.jpg").convert('RGB')
    a = ask(img, RUB.format(cap=it['caption'])); b = ask(img, RUB.format(cap=it['mismatch_caption'])); c = ask(img, CLS, 8)
    out.write(json.dumps({'id':it['id'],'true':js(a),'true_raw':a,'mismatch':js(b),'mismatch_raw':b,'cls':c.lower().strip(' .')})+'\n'); out.flush()
    if i%20==0: print(i, round(time.time()-t0), a, c, flush=True)
print('done', time.time()-t0)
