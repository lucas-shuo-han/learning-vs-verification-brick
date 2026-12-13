"""Loopback-only A800 inference for the unchanged local Brickwright harness."""
import argparse,base64,io,json,time,traceback,os,threading,fcntl,hashlib
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
os.environ.update(TOKENIZERS_PARALLELISM='false',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
import torch
from transformers import AutoProcessor,Qwen3_5ForConditionalGeneration
from transformers.generation.streamers import BaseStreamer
from peft import PeftModel
from PIL import Image
from qwen35_generation import configure
from qwen35_sampling import processors
ROOT=Path('/work/home/scnumjleht/remote_project')
RUN=ROOT/'output/qwen35_2b_curriculum_20261122T074430Z'
parser=argparse.ArgumentParser();parser.add_argument('--worker-id',type=int,default=0)
parser.add_argument('--pool-size',type=int,default=8)
parser.add_argument('--temperature',type=float,default=0.7)
parser.add_argument('--top-p',type=float,default=0.8)
parser.add_argument('--top-k',type=int,default=20)
parser.add_argument('--presence-penalty',type=float,default=0.0)
parser.add_argument('--max-new-tokens',type=int,default=65536)
parser.add_argument('--adapter-map',type=Path)
args=parser.parse_args();PORT=19088+args.worker_id
torch.set_num_threads(1);torch.manual_seed(42)
# Eight allocator budgets leave room for CUDA contexts and non-PyTorch allocations.
torch.cuda.set_per_process_memory_fraction(0.88/args.pool_size,0)
STATE={'worker_id':args.worker_id,'ready':False,'stage':'loading'}
processor=AutoProcessor.from_pretrained(ROOT/'models/Qwen3.5-2B',local_files_only=True)
model=Qwen3_5ForConditionalGeneration.from_pretrained(ROOT/'models/Qwen3.5-2B',local_files_only=True,
    dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa')
ADAPTERS=json.loads(args.adapter_map.read_text()) if args.adapter_map else {
    'le15':str(RUN/'checkpoint_after_le15'),'16to30_partial':str(RUN/'checkpoint_before_shutdown')}
first=next(iter(ADAPTERS));model=PeftModel.from_pretrained(model,ADAPTERS[first],adapter_name=first)
for name,path in ADAPTERS.items():
    if name!=first:model.load_adapter(path,adapter_name=name)
model.eval()
PROFILE=configure(model,processor)
model.generation_config.temperature=args.temperature
model.generation_config.top_p=args.top_p;model.generation_config.top_k=args.top_k
PROFILE.update(temperature=args.temperature,top_p=args.top_p,top_k=args.top_k,
    presence_penalty=args.presence_penalty,repetition_penalty=1.0,max_new_tokens=args.max_new_tokens,
    decoding='Qwen non-thinking multimodal sampling')
LOCK=threading.Lock()
class Progress(BaseStreamer):
    def __init__(self,prefill_lock):self.prompt=True;self.tokens=0;self.started=time.perf_counter();self.prefill_lock=prefill_lock
    def put(self,value):
        if self.prompt:self.prompt=False;return
        if self.tokens==0:fcntl.flock(self.prefill_lock,fcntl.LOCK_UN)
        self.tokens+=value.numel()
        STATE.update(stage='generating',tokens=self.tokens,elapsed_seconds=time.perf_counter()-self.started)
        if self.tokens%512==0:
            print(json.dumps({'event':'generation_progress',**STATE}),flush=True)
    def end(self):pass

def generate(data):
    assert data['checkpoint']=='base' or data['checkpoint'] in model.peft_config
    STATE.update(stage='preparing',request_id=data['request_id'],sample_id=data['sample_id'],checkpoint=data['checkpoint'],tokens=0)
    if data['checkpoint']!='base':model.set_adapter(data['checkpoint'])
    messages=data['messages']
    stable_id=f"{data['sample_id']}/{data.get('seed',42)}/"+data['request_id'].split('/')[2]
    torch.manual_seed(int(hashlib.sha256(stable_id.encode()).hexdigest()[:8],16))
    for message in messages:
        if isinstance(message.get('content'),list):
            for part in message['content']:
                if part['type']=='image_url':
                    url=part['image_url']['url'];assert url.startswith('data:image/')
                    img=Image.open(io.BytesIO(base64.b64decode(url.split(',',1)[1]))).convert('RGB')
                    part.clear();part.update(type='image',image=img)
        for call in message.get('tool_calls',[]):
            if isinstance(call['function']['arguments'],str):call['function']['arguments']=json.loads(call['function']['arguments'])
    started=time.perf_counter()
    inputs=processor.apply_chat_template(messages,tools=data['tools'],tokenize=True,add_generation_prompt=True,
        enable_thinking=False,return_dict=True,return_tensors='pt').to('cuda')
    # Serialize the temporary prefill peak; decoding remains concurrent across all workers.
    STATE['stage']='waiting_prefill'
    with (ROOT/'logs/inference_prefill.lock').open('a+b') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX);STATE['stage']='prefilling'
        try:
            import contextlib
            mode=model.disable_adapter() if data['checkpoint']=='base' else contextlib.nullcontext()
            with mode,torch.inference_mode():
                output=model.generate(**inputs,max_new_tokens=args.max_new_tokens,do_sample=True,use_cache=True,logits_to_keep=1,
                    logits_processor=processors(inputs['input_ids'].shape[1],args.presence_penalty),streamer=Progress(lock))
        finally:fcntl.flock(lock,fcntl.LOCK_UN)
    ids=output[0,inputs['input_ids'].shape[1]:].tolist();count=len(ids)
    eos=model.generation_config.eos_token_id;eos=eos if isinstance(eos,list) else [eos]
    while ids and ids[-1] in eos:ids.pop()
    value=dict(text=processor.tokenizer.decode(ids,skip_special_tokens=False),prompt_tokens=inputs['input_ids'].shape[1],
        completion_tokens=count,elapsed_seconds=time.perf_counter()-started,request_id=data['request_id'],
        checkpoint=data['checkpoint'],worker_id=args.worker_id,
        checkpoint_path=ADAPTERS.get(data['checkpoint'],'official Qwen3.5-2B; adapters disabled'))
    print(json.dumps({k:v for k,v in value.items() if k!='text'}),flush=True)
    STATE['stage']='idle'
    return value

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body=json.dumps({**STATE,'device':torch.cuda.get_device_name(),'adapters':list(model.peft_config),
            'max_new_tokens':args.max_new_tokens,'generation_profile':PROFILE,'memory_allocated_gib':torch.cuda.memory_allocated()/2**30}).encode()
        self.send_response(200);self.end_headers();self.wfile.write(body)
    def do_POST(self):
        try:
            data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            with LOCK:value=generate(data)
            body=json.dumps(value,ensure_ascii=False).encode();status=200
        except Exception:
            STATE['stage']='request_error'
            body=json.dumps({'error':traceback.format_exc(),**STATE}).encode();status=500;print(body.decode(),flush=True)
            torch.cuda.empty_cache()
        self.send_response(status);self.end_headers();self.wfile.write(body)

STATE.update(ready=True,stage='idle')
STATE['checkpoint_paths']=ADAPTERS
print(f'READY 127.0.0.1:{PORT}',flush=True)
ThreadingHTTPServer(('127.0.0.1',PORT),Handler).serve_forever()
