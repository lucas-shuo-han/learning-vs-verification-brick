"""After training only: evaluate two adapters with the local original Brickwright harness."""
import argparse,base64,contextlib,hashlib,importlib.util,io,json,os,re,sys,time,traceback,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent;PROJECT=ROOT.parent
BRICK_ENV=Path('E:/anaconda3/envs/brick')
sys.path.append(str(BRICK_ENV/'Lib/site-packages'))
DLL_HANDLES=[]
if os.name=='nt':
    for directory in [BRICK_ENV/'Library/bin',BRICK_ENV/'DLLs']:
        if directory.exists():DLL_HANDLES.append(os.add_dll_directory(str(directory)))
for package in ['bricklayer','brickwright']:
    sys.path.insert(0,str(PROJECT/'brickwright/packages'/package/'src'))
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',TOKENIZERS_PARALLELISM='false',
                  LITELLM_LOCAL_MODEL_COST_MAP='True',LDRAW_LIBRARY_PATH=str(PROJECT/'brickwright/ldraw-library'),
                  HF_HOME=str(ROOT/'temp/huggingface'),XDG_CACHE_HOME=str(ROOT/'temp/cache'),
                  TEMP=str(ROOT/'temp'),TMP=str(ROOT/'temp'))


def dump(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=str),encoding='utf-8');tmp.replace(path)


def parse_calls(text,tools):
    schemas={tool['function']['name']:tool['function'].get('parameters',{}).get('properties',{}) for tool in tools}
    calls=[]
    for body in re.findall(r'<tool_call>\s*(.*?)\s*</tool_call>',text,re.S):
        if body.lstrip().startswith('{'):
            data=json.loads(body);name=data['name'];arguments=data.get('arguments',{})
            if isinstance(arguments,str):arguments=json.loads(arguments)
        else:
            match=re.search(r'<function=([^>]+)>(.*?)</function>',body,re.S)
            if not match:continue
            name=match.group(1).strip();arguments={}
            for parameter,value in re.findall(r'<parameter=([^>]+)>(.*?)</parameter>',match.group(2),re.S):
                parameter=parameter.strip()
                if value.startswith('\n'):value=value[1:]
                if value.endswith('\n'):value=value[:-1]
                if schemas.get(name,{}).get(parameter,{}).get('type')!='string':
                    try:value=json.loads(value.strip())
                    except json.JSONDecodeError:pass
                arguments[parameter]=value
        calls.append({'id':'call_'+uuid.uuid4().hex[:20],'type':'function',
                      'function':{'name':name,'arguments':json.dumps(arguments,ensure_ascii=False)}})
    return calls


def messages_for_processor(messages):
    from PIL import Image
    result=[]
    for original in messages:
        message=json.loads(json.dumps(original))
        if isinstance(message.get('content'),list):
            for part in message['content']:
                if part['type']=='image_url':
                    url=part['image_url']['url'];assert url.startswith('data:image/')
                    image=Image.open(io.BytesIO(base64.b64decode(url.split(',',1)[1]))).convert('RGB')
                    part.clear();part.update(type='image',image=image)
        for call in message.get('tool_calls',[]):
            if isinstance(call['function']['arguments'],str):call['function']['arguments']=json.loads(call['function']['arguments'])
        result.append(message)
    return result


@contextlib.contextmanager
def render_lock():
    import msvcrt
    path=PROJECT/'output/icl-combine-model/render.lock';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+b') as f:
        if path.stat().st_size==0:f.write(b'0');f.flush()
        while True:
            try:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1);break
            except OSError:time.sleep(0.25)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--model-dir',type=Path,required=True)
    parser.add_argument('--adapter',type=Path,required=True);parser.add_argument('--group',choices=['le15','16to30','all'],required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--inference-url');parser.add_argument('--remote-checkpoint')
    parser.add_argument('--sample-id')
    parser.add_argument('--temperature',type=float,default=0.7)
    parser.add_argument('--top-p',type=float,default=0.8);parser.add_argument('--top-k',type=int,default=20)
    parser.add_argument('--presence-penalty',type=float,default=0.0)
    parser.add_argument('--max-new-tokens',type=int,default=65536)
    parser.add_argument('--record-root',type=Path)
    parser.add_argument('--cases-file',type=Path,default=ROOT/'test_assets/test_cases.json')
    parser.add_argument('--seed',type=int,default=42);parser.add_argument('--repeat-limit',type=int,default=3)
    parser.add_argument('--iteration',type=int,default=0)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    # Verify the local core implementation is identical to the teacher's frozen core.
    snapshot=json.loads((ROOT/'test_assets/source_snapshot.json').read_text())
    for relative,expected in snapshot['files'].items():
        if '/src/' in relative and '/experiments/' not in relative and '__pycache__' not in relative:
            source=PROJECT/'brickwright'/relative
            assert source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==expected,'Core source differs: '+relative
    from litellm import ModelResponse
    from brickwright.config import Config,Effort
    from brickwright.record import Record
    from brickwright.driver import loop
    from brickwright.driver.narration import Narrator
    from rich.console import Console
    from unittest.mock import patch
    if not args.inference_url:
        import torch
        from transformers import AutoProcessor,Qwen3_5ForConditionalGeneration
        from peft import PeftModel
        torch.set_num_threads(2);torch.manual_seed(42)
        processor=AutoProcessor.from_pretrained(args.model_dir,local_files_only=True)
        if not torch.cuda.is_available():raise RuntimeError('Local CUDA GPU is required for practical agent evaluation')
        free,_=torch.cuda.mem_get_info()
        if free<5.5*2**30:raise RuntimeError('Local GPU has less than 5.5 GiB free')
        model=Qwen3_5ForConditionalGeneration.from_pretrained(args.model_dir,local_files_only=True,dtype=torch.bfloat16,
            device_map={'':'cuda:0'},attn_implementation='sdpa')
        model=PeftModel.from_pretrained(model,args.adapter).eval()
        from qwen35_generation import configure
        configure(model,processor)
        model.generation_config.temperature=args.temperature
        model.generation_config.top_p=args.top_p;model.generation_config.top_k=args.top_k
    module=importlib.util.spec_from_file_location('saved_teacher_archive',ROOT/'test_assets/archive_teacher.py')
    archive_module=importlib.util.module_from_spec(module);module.loader.exec_module(archive_module)
    case_groups=json.loads(args.cases_file.read_text(encoding='utf-8'))
    cases=[dict(case,test_cohort=name) for name in (list(case_groups) if args.group=='all' else [args.group]) for case in case_groups[name]]
    if args.sample_id:
        cases=[case for case in cases if case['sample_id']==args.sample_id]
        assert len(cases)==1,'Unknown or duplicate sample ID'
    expected_system=json.loads((ROOT/'test_assets/system_message.json').read_text(encoding='utf-8'))
    expected_tools=json.loads((ROOT/'test_assets/tools.json').read_text(encoding='utf-8'))
    settings={'checkpoint':args.remote_checkpoint if args.inference_url else str(args.adapter),'group':args.group,'max_turns':30,'max_validations':50,
              'max_new_tokens':args.max_new_tokens,'do_sample':True,'temperature':args.temperature,'top_p':args.top_p,'top_k':args.top_k,
              'repetition_penalty':1.0,'presence_penalty':args.presence_penalty,'eos_token_id':[248046,248044],
              'seed':args.seed,'repeat_limit':args.repeat_limit,'iteration':args.iteration,'test_works':len(cases),
              'prompt_sha256':hashlib.sha256(expected_system['content'].encode()).hexdigest(),
              'prompt_suffix':'Once the result matches the description, finalize it. Do not repeatedly refine minor details.',
              'source':'local brickwright core, checked against teacher source snapshot','test_scope':'matched trajectory-length cohort'}
    settings['inference_backend']='remote A800' if args.inference_url else 'local GPU'
    settings['remote_checkpoint']=args.remote_checkpoint
    settings['record_root']=str(args.record_root) if args.record_root else None
    marker=args.adapter/'checkpoint_complete.json'
    settings['training_checkpoint']=json.loads(marker.read_text()) if marker.exists() and args.remote_checkpoint in [None,'le15','16to30_partial'] else {}
    settings['second_stage_training_complete']=args.adapter.name=='checkpoint_after_16to30' if 'shutdown' in args.adapter.name or '16to30' in args.adapter.name else None
    dump(args.output/'configuration.json',settings)
    results=[]
    for case in cases:
        task=args.output/case['sample_id'];receipt=task/'receipt.json'
        if receipt.exists():results.append(json.loads(receipt.read_text()));continue
        config=Config(model='local/qwen3.5-2b-lora',effort=Effort.NONE,max_turns=30,max_validations=50,max_cost=5,
                      request_timeout=600,build_timeout=120,render_timeout=300,records_dir=args.record_root or task/'records',subagents_enabled=False,max_critique_rounds=0)
        record=Record.create(config,prompt=case['prompt']);archive=archive_module.Archive(record.path)
        class Runtime(loop.AgentRuntime):
            def __init__(self):self.pending=[]
            def system_message(self,cfg):
                message=super().system_message(cfg)
                message['content']+='\n\n'+settings['prompt_suffix']
                assert message==expected_system,'System prompt drift'
                return message
            def available_tools(self,cfg):
                tools=super().available_tools(cfg);assert tools==expected_tools,'Tool schema drift';return tools
            def execute_tool(self,rec,cfg,name,arguments):
                before=archive.inventory(rec);call_id=None
                for i,call in enumerate(self.pending):
                    if call['name']==name and call['arguments']==arguments:call_id=call['id'];del self.pending[:i+1];break
                if name in {'render','finalize'}:
                    with render_lock():outcome=super().execute_tool(rec,cfg,name,arguments)
                else:outcome=super().execute_tool(rec,cfg,name,arguments)
                archive.tool(rec,name,arguments,outcome,call_id,before);return outcome
        from experiment_logic import RepeatGuard,RepeatedAction
        guard=RepeatGuard(args.repeat_limit)
        runtime=Runtime();started=time.time()
        def complete(**kwargs):
            folder=archive.request(kwargs,record.source_sha256)
            call_started=time.perf_counter()
            if args.inference_url:
                import urllib.request
                request_id=f'{args.remote_checkpoint}/{case["sample_id"]}/{archive.requests:04d}/{uuid.uuid4().hex}'
                body=json.dumps(dict(messages=kwargs['messages'],tools=kwargs['tools'],checkpoint=args.remote_checkpoint,
                    sample_id=case['sample_id'],request_id=request_id,seed=args.seed)).encode()
                request=urllib.request.Request(args.inference_url,data=body,headers={'Content-Type':'application/json'})
                with urllib.request.urlopen(request,timeout=7200) as reply:remote=json.load(reply)
                assert remote.get('request_id')==request_id,'Inference response request ID mismatch'
                assert remote.get('checkpoint')==args.remote_checkpoint,'Inference response checkpoint mismatch'
                if remote.get('checkpoint_path'):
                    settings['actual_checkpoint_path']=remote['checkpoint_path'];dump(args.output/'configuration.json',settings)
                text=remote['text'];new_tokens=remote['completion_tokens'];prompt_tokens=remote['prompt_tokens']
                dump(folder/'remote_inference.json',{k:v for k,v in remote.items() if k!='text'})
            else:
                inputs=processor.apply_chat_template(messages_for_processor(kwargs['messages']),tools=kwargs['tools'],
                    tokenize=True,add_generation_prompt=True,enable_thinking=False,return_dict=True,return_tensors='pt')
                inputs={k:v.to('cuda') if hasattr(v,'to') else v for k,v in inputs.items()}
                from qwen35_sampling import processors
                with torch.inference_mode():generated=model.generate(**inputs,max_new_tokens=args.max_new_tokens,do_sample=True,use_cache=True,logits_to_keep=1,
                    logits_processor=processors(inputs['input_ids'].shape[1],args.presence_penalty))
                ids=generated[0,inputs['input_ids'].shape[1]:].tolist();new_tokens=len(ids)
                eos=model.generation_config.eos_token_id;eos=eos if isinstance(eos,list) else [eos]
                while ids and ids[-1] in eos:ids.pop()
                text=processor.tokenizer.decode(ids,skip_special_tokens=False);prompt_tokens=inputs['input_ids'].shape[1]
            try:calls=parse_calls(text,kwargs['tools'])
            except Exception as error:dump(folder/'parse_error.json',{'error':str(error),'raw':text});calls=[]
            content=re.sub(r'<tool_call>.*?</tool_call>','',text,flags=re.S).strip() if calls else text
            reason='length' if new_tokens>=args.max_new_tokens else 'tool_calls' if calls else 'stop'
            response=ModelResponse(model=config.model,choices=[{'index':0,'finish_reason':reason,'message':
                {'role':'assistant','content':content,'tool_calls':calls or None}}],usage={'prompt_tokens':prompt_tokens,
                'completion_tokens':new_tokens,'total_tokens':prompt_tokens+new_tokens})
            response._hidden_params['response_cost']=0.0
            archive_module.dump(folder/'response.json',response.model_dump());dump(folder/'raw_generation.json',{'text':text})
            dump(folder/'usage.json',{'elapsed_seconds':time.perf_counter()-call_started,'usage':response.usage.model_dump(),'response_model':config.model})
            archive.event('response',turn=archive.requests,elapsed=time.perf_counter()-call_started)
            if guard.observe(calls,content):
                dump(record.path/'loop_stop.json',{'turn':archive.requests,'consecutive':guard.count,
                    'action':guard.previous,'third_action_executed':False})
                raise RepeatedAction('Three consecutive identical actions')
            runtime.pending=[{'id':c['id'],'name':c['function']['name'],'arguments':json.loads(c['function']['arguments'])} for c in calls]
            return response
        error=None;report=None;loop_stopped=False
        try:
            with patch.object(loop,'litellm_complete',lambda:complete):
                report=loop.run_agent(record,config,runtime=runtime,narrator=Narrator(Console(quiet=True)))
        except RepeatedAction:loop_stopped=True
        except Exception:error=traceback.format_exc()
        meta=record.read_meta().model_dump(mode='json')
        value={**case,'group':args.group,'checkpoint':settings['checkpoint'],'record':str(record.path),'elapsed_seconds':time.time()-started,
               'finalized':meta.get('finalized',False),'turns':meta.get('turns',0),'stop_reason':meta.get('stop_reason'),
               'error':error,'report':report.model_dump(mode='json') if report else None,'semantic_review':'not_reviewed',
               'repeated_rounds':guard.repeated_rounds,'seed':args.seed,'repeated_action':loop_stopped}
        if loop_stopped:value['stop_reason']='repeated_action'
        dump(receipt,value);results.append(value)
        breakdown={name:{'completed':sum(x['test_cohort']==name for x in results),
                         'finalized':sum(bool(x['finalized']) and x['test_cohort']==name for x in results)} for name in case_groups}
        dump(args.output/'summary.json',{'completed':len(results),'total':len(cases),'finalized':sum(bool(x['finalized']) for x in results),
                                        'by_test_cohort':breakdown,'results':results})
        print('EVALUATED',args.group,case['sample_id'],value['finalized'],value['turns'],flush=True)


if __name__=='__main__':main()
