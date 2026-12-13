"""Qwen tokenizer defines chat termination; never inherit the base text-config EOS alone."""
def configure(model,processor):
    tok=processor.tokenizer
    im_end=tok.convert_tokens_to_ids('<|im_end|>')
    text_end=tok.convert_tokens_to_ids('<|endoftext|>')
    im_start=tok.convert_tokens_to_ids('<|im_start|>')
    assert len({im_end,text_end,im_start})==3 and tok.eos_token_id==im_end
    cfg=model.generation_config
    cfg.eos_token_id=[im_end,text_end]
    cfg.pad_token_id=tok.pad_token_id
    cfg.bos_token_id=tok.bos_token_id
    cfg.do_sample=True;cfg.temperature=0.7;cfg.top_p=0.8;cfg.top_k=20
    cfg.repetition_penalty=1.0
    cfg.use_cache=True
    # Cap is a resource bound, not a target length. Tool turns normally stop at im_end.
    cfg.max_new_tokens=65536
    return {'eos_token_id':cfg.eos_token_id,'pad_token_id':cfg.pad_token_id,
            'bos_token_id':cfg.bos_token_id,'assistant_start_token_id':im_start,
            'thinking':False,'do_sample':True,'temperature':0.7,'top_p':0.8,'top_k':20,
            'max_new_tokens':65536,'repetition_penalty':1.0,
            'presence_penalty':0.0,'note':'No presence penalty: preserve legitimate repeated identifiers in code; validate sampling in preflight.'}
