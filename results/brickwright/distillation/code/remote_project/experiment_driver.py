"""Five isolated agents and shared progress/report helpers; no provider keys persisted."""
import concurrent.futures,json,queue,subprocess,sys,time,urllib.request
from pathlib import Path
from evaluate_local_brickwright import dump,ROOT
HOME=ROOT/'output/dg1'
LIVE=ROOT/'output/overnight_20261122'
REMOTE='/work/home/scnumjleht/remote_project'

def health(i):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{19088+i}/',timeout=3) as r:return json.load(r)
    except Exception as error:return {'worker_id':i,'ready':False,'error':str(error)}

def wait_pool(recover=False):
    for attempt in range(120):
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:states=list(pool.map(health,range(5)))
        if all(x.get('ready') and x.get('generation_profile',{}).get('eos_token_id')==[248046,248044]
            and x.get('max_new_tokens')==4096 and x.get('generation_profile',{}).get('presence_penalty')==0 for x in states):return
        if recover and attempt==5 and not any(x.get('ready') for x in states):
            # Resume only when no training job is occupying the shared GPU.
            active=json.loads(remote_python("""from pathlib import Path
import json
r=Path('/work/home/scnumjleht/remote_project');running=[];inference=[]
for p in (r/'output/dg1').glob('train*/launch.json'):
 d=json.loads(p.read_text());cmd=Path('/proc/'+str(d['pid'])+'/cmdline')
 if cmd.exists() and b'train_' in cmd.read_bytes():running.append(d['pid'])
pool=r/'logs/test_inference_pool.json'
if pool.exists():
 for d in json.loads(pool.read_text()):
  cmd=Path('/proc/'+str(d['pid'])+'/cmdline')
  if cmd.exists() and b'test_inference_server.py' in cmd.read_bytes():inference.append(d['pid'])
print(json.dumps({'training':running,'inference':inference}))
"""))
            if active['training']:raise RuntimeError('Cannot recover inference pool while training is still active')
            if not active['inference']:restart_pool();return
        time.sleep(5)
    raise RuntimeError('SSH tunnel or five inference workers unavailable')

def receipts(folder):
    values=[]
    for path in (folder/'jobs').glob('*/*/receipt.json'):
        value=json.loads(path.read_text(encoding='utf-8'));job=path.parents[1]
        config=job/'configuration.json';dispatch=job/'dispatch.json'
        if config.exists() and dispatch.exists():
            cfg=json.loads(config.read_text(encoding='utf-8'));sent=json.loads(dispatch.read_text(encoding='utf-8'))
            alias=cfg.get('remote_checkpoint')
            if alias and alias==sent.get('checkpoint') and value['checkpoint']==cfg.get('checkpoint') and value['checkpoint']!=alias:
                value['legacy_checkpoint_metadata']=value['checkpoint'];value['checkpoint']=alias
        values.append(value)
    return values

def summarize(folder,selected=None):
    values=receipts(folder)
    if selected is not None:values=[r for r in values if (r['sample_id'],r['seed']) in selected]
    summary={'completed':len(values),'finalized':sum(bool(x['finalized']) for x in values),
        'loops':sum(bool(x.get('repeated_action')) for x in values),'errors':sum(bool(x.get('error')) for x in values),
        'repeated_rounds':sum(x.get('repeated_rounds',0) for x in values),'results':values}
    dump(folder/'summary.json',summary);return summary

def batch(stage,checkpoint,cases_file,seeds=(42,),iteration=0,limit_cases=None):
    folder=HOME/stage;folder.mkdir(parents=True,exist_ok=True)
    grouped=json.loads(cases_file.read_text(encoding='utf-8'));cases=[c for group in grouped.values() for c in group]
    if limit_cases:cases=cases[:limit_cases]
    queue_=queue.Queue()
    for seed in seeds:
        for case in cases:queue_.put((case,seed))
    planned=len(cases)*len(seeds)
    selected={(case['sample_id'],seed) for case in cases for seed in seeds}
    existing={(r['sample_id'],r['seed']):r for r in receipts(folder) if (r['sample_id'],r['seed']) in selected}
    for identity,value in existing.items():
        if value.get('error'):raise RuntimeError(f'Existing error receipt requires inspection: {identity}')
        assert value['checkpoint']==checkpoint,'Resume checkpoint mismatch'
    if selected<=existing.keys():return summarize(folder,selected)
    # Keep the established Markdown entrypoint working across each stage.
    dump(LIVE/'active_agent_test.json',{'tests_dir':str(HOME),'title':stage,'concurrency':5,'max_new_tokens':4096,
        'labels':[stage],'cases_file':str(cases_file)})
    wait_pool(recover=True)
    def slot(worker):
        while True:
            try:case,seed=queue_.get_nowait()
            except queue.Empty:return
            name=case['sample_id'];job=folder/'jobs'/f'{name}_s{seed}';receipt=job/name/'receipt.json'
            if receipt.exists():
                existing=json.loads(receipt.read_text(encoding='utf-8'))
                if existing.get('error'):raise RuntimeError(f'Existing error receipt requires inspection: {receipt}')
                assert existing['sample_id']==name and existing['seed']==seed and existing['checkpoint']==checkpoint,'Resume identity mismatch'
                continue
            job.mkdir(parents=True,exist_ok=True)
            # Short paths avoid Windows MAX_PATH even for 64-character asset names.
            records=HOME/'r'/stage/f'{name[7:]}_{seed}'
            adapter=ROOT/'output/overnight_20261122/checkpoints'/('checkpoint_after_le15' if checkpoint=='le15' else 'checkpoint_before_shutdown')
            cmd=[sys.executable,'-X','utf8','-u',str(ROOT/'evaluate_local_brickwright.py'),'--model-dir',str(ROOT/'temp/models/Qwen3.5-2B'),
                '--adapter',str(adapter),'--group','all','--cases-file',str(cases_file),'--sample-id',name,
                '--output',str(job),'--record-root',str(records),'--seed',str(seed),'--repeat-limit','3',
                '--inference-url',f'http://127.0.0.1:{19088+worker}/','--remote-checkpoint',checkpoint,'--max-new-tokens','4096',
                '--temperature','0.7','--top-p','0.8','--top-k','20','--presence-penalty','0','--iteration',str(iteration)]
            with (job/'process.log').open('ab') as log:
                p=subprocess.Popen(cmd,stdout=log,stderr=log)
                dump(job/'dispatch.json',{'pid':p.pid,'worker_id':worker,'checkpoint':checkpoint,'seed':seed,'sample_id':name,'started':time.time()})
                code=p.wait()
            dump(job/'exit.json',{'returncode':code,'receipt':str(receipt),'receipt_exists':receipt.exists()})
            if code or not receipt.exists():raise RuntimeError(f'Agent infrastructure failure: {job}')
            value=json.loads(receipt.read_text(encoding='utf-8'))
            if value.get('error'):raise RuntimeError(f'Agent infrastructure/model request error: {job}; inspect receipt')
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        futures=[pool.submit(slot,i) for i in range(5)]
        while not all(f.done() for f in futures):
            summary=summarize(folder,selected)
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as hp:states=list(hp.map(health,range(5)))
            dump(HOME/'worker_health.json',states)
            dump(LIVE/'monitor_status.json',{'stage':'evaluation_running','checkpoint':stage,'completed':summary['completed'],
                'total':planned,'time':time.time(),'workers':states,'concurrency':5,'model_checkpoint':checkpoint})
            dump(HOME/'pipeline_stage.json',{'stage':stage,'checkpoint':checkpoint,'completed':summary['completed'],'total':planned,'time':time.time()})
            time.sleep(10)
        for f in futures:f.result()
    summary=summarize(folder,selected)
    assert summary['completed']==planned,(stage,summary['completed'],planned)
    return summary

def command(args,input=None,timeout=120):
    r=subprocess.run(args,input=input,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if r.returncode:raise RuntimeError(r.stderr.decode('utf-8',errors='replace')[-2000:])
    return r.stdout.decode('utf-8',errors='replace')

def remote_python(source,timeout=120):return command(['wsl','ssh','scnet','/opt/conda/bin/python -'],input=source.encode(),timeout=timeout)

def stop_pool():
    remote_python("""from pathlib import Path
import json,os,signal,time
r=Path('/work/home/scnumjleht/remote_project')
for row in json.loads((r/'logs/test_inference_pool.json').read_text()):
 p=Path(f'/proc/{row["pid"]}/cmdline')
 if p.exists() and b'test_inference_server.py' in p.read_bytes():os.kill(row['pid'],signal.SIGTERM)
time.sleep(3)
""")

def restart_pool(extra=None):
    extra=extra or {}
    source="""from pathlib import Path
import json,subprocess,time
r=Path('/work/home/scnumjleht/remote_project')
p=r/'logs/evaluation_adapters.json';m=json.loads(p.read_text());m.update(EXTRA);p.write_text(json.dumps(m,indent=2))
pool=[]
for i in range(5):
 log=(r/f'logs/evaluation_worker_{i}.log').open('ab')
 child=subprocess.Popen(['/opt/conda/bin/python','-u',str(r/'test_inference_server.py'),'--worker-id',str(i),'--pool-size','5','--max-new-tokens','4096','--adapter-map',str(p)],stdout=log,stderr=log,start_new_session=True)
 pool.append({'worker_id':i,'pid':child.pid,'port':19088+i});time.sleep(1)
(r/'logs/test_inference_pool.json').write_text(json.dumps(pool,indent=2))
""".replace('EXTRA',repr(extra))
    remote_python(source);wait_pool()
