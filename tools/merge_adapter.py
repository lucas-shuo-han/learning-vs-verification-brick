"""Merge a released LoRA adapter into Qwen2.5-1.5B-Instruct so vLLM can load it.
  python tools/merge_adapter.py checkpoints/ep1 merged/ep1
"""
import sys

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = "Qwen/Qwen2.5-1.5B-Instruct"

if __name__ == "__main__":
    adapter, out = sys.argv[1:3]
    model = AutoModelForCausalLM.from_pretrained(BASE, torch_dtype=torch.float16)
    PeftModel.from_pretrained(model, adapter).merge_and_unload().save_pretrained(out)
    AutoTokenizer.from_pretrained(BASE).save_pretrained(out)
