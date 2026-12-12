"""Prepare held-out cohort lists, then supervise the two requested training groups."""
from pathlib import Path
import json,os,subprocess,time
from select_curriculum import select
r=Path(__file__).resolve().parent
output=r/'output'/('qwen35_2b_curriculum_'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime()))
pointer=r/'logs/curriculum_current.json'
pointer.write_text(json.dumps({'output':str(output),'supervisor_pid':os.getpid(),'started':time.time()},indent=2))
try:
    _,manifest=select(r);print('COHORTS_PREPARED',json.dumps(manifest),flush=True)
    subprocess.run(['/opt/conda/bin/python','-u',str(r/'train_curriculum_2b.py'),'--root',str(r),'--output',str(output)],check=True)
except Exception as error:
    output.mkdir(parents=True,exist_ok=True)
    (output/'process_exit.json').write_text(json.dumps({'success':False,'error':str(error),'time':time.time()}))
    raise
else:
    (output/'process_exit.json').write_text(json.dumps({'success':True,'time':time.time()}))
