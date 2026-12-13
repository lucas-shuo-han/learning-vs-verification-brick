"""OpenAI-style presence penalty, applied once per token seen in generated output."""
import torch
from transformers import LogitsProcessor,LogitsProcessorList
class GeneratedPresencePenalty(LogitsProcessor):
    def __init__(self,prompt_length,penalty):self.prompt_length=prompt_length;self.penalty=penalty
    def __call__(self,input_ids,scores):
        generated=input_ids[:,self.prompt_length:]
        if not generated.numel() or not self.penalty:return scores
        seen=torch.zeros_like(scores,dtype=torch.bool)
        seen.scatter_(1,generated,True)
        return scores-seen.to(scores.dtype)*self.penalty
def processors(prompt_length,penalty):
    return LogitsProcessorList([GeneratedPresencePenalty(prompt_length,penalty)]) if penalty else LogitsProcessorList()
