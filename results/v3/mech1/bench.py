import os,sys,glob,time
os.environ["HF_HUB_OFFLINE"]="1"; os.environ.setdefault("HF_HOME",r"D:\devcache\huggingface")
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache
from peft import PeftModel
H=r"D:\devcache\huggingface\hub"
B=glob.glob(H+r"\models--unsloth--Llama-3.2-1B-Instruct\snapshots\*")[0]
A=glob.glob(H+r"\models--AvaLovelace--BrickGPT\snapshots\*")[0]
tok=AutoTokenizer.from_pretrained(A)
for dt in (torch.float32,torch.bfloat16):
    m=AutoModelForCausalLM.from_pretrained(B,dtype=dt); m=PeftModel.from_pretrained(m,A).merge_and_unload().eval()
    for th in (6,10,14):
        torch.set_num_threads(th)
        for bs,n in ((1,2),(4,2),(8,2)):
            c=DynamicCache()
            with torch.inference_mode():
                m(input_ids=torch.randint(0,1000,(bs,700)),past_key_values=c,use_cache=True)
                t=time.time()
                for _ in range(10): m(input_ids=torch.randint(0,1000,(bs,n)),past_key_values=c,use_cache=True)
            print(dt,th,"bs",bs,"ms/forward",round(100*(time.time()-t),1),flush=True)
