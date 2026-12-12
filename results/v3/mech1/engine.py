"""Batched CPU engine for the official BrickGPT adapter (exact logits, per-slot KV, O(1) rollback).

Only the allowed token ids of each grammar position are scored, which is what official logit masking
samples from (softmax over the allowed ids at temperature T; top_k / top_p are None there).
"""
import glob
import os

if not os.environ.get("MECH_KAGGLE"):
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ.setdefault("HF_HOME", r"D:\devcache\huggingface")
import numpy as np
import torch
import torch.nn.functional as F

if os.environ.get("MECH_KAGGLE"):
    from huggingface_hub import snapshot_download
    BASE = snapshot_download("unsloth/Llama-3.2-1B-Instruct")
    ADAPTER = snapshot_download("AvaLovelace/BrickGPT")
else:
    HUB = r"D:\devcache\huggingface\hub"
    BASE = glob.glob(HUB + r"\models--unsloth--Llama-3.2-1B-Instruct\snapshots\*")[0]
    ADAPTER = glob.glob(HUB + r"\models--AvaLovelace--BrickGPT\snapshots\*")[0]


def load_hf():
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(ADAPTER)
    m = AutoModelForCausalLM.from_pretrained(BASE, dtype=torch.float32, attn_implementation="sdpa")
    return tok, PeftModel.from_pretrained(m, ADAPTER).merge_and_unload().eval()


class Engine:
    def __init__(self, hf, slots, maxlen):
        c, m = hf.config, hf.model
        self.S, self.L, self.nh, self.nk = slots, c.num_hidden_layers, c.num_attention_heads, c.num_key_value_heads
        self.hd = c.hidden_size // self.nh
        self.emb = m.embed_tokens.weight.data
        self.head = hf.lm_head.weight.data
        self.layers = [(l.self_attn.q_proj.weight.data, l.self_attn.k_proj.weight.data, l.self_attn.v_proj.weight.data,
                        l.self_attn.o_proj.weight.data, l.mlp.gate_proj.weight.data, l.mlp.up_proj.weight.data,
                        l.mlp.down_proj.weight.data, l.input_layernorm.weight.data, l.post_attention_layernorm.weight.data)
                       for l in m.layers]
        self.norm_w, self.eps = m.norm.weight.data, c.rms_norm_eps
        cos, sin = m.rotary_emb(torch.zeros(1, 1, c.hidden_size), torch.arange(maxlen)[None])
        self.cos, self.sin = cos[0], sin[0]
        self.K = [torch.zeros(slots, self.nk, maxlen, self.hd) for _ in range(self.L)]
        self.V = [torch.zeros(slots, self.nk, maxlen, self.hd) for _ in range(self.L)]
        self.written = [[] for _ in range(slots)]
        self.maxlen, self.forwards, self.slot_forwards = maxlen, 0, 0

    def _rms(self, x, w):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * w

    def _fwd(self, slots, toks):
        """toks[i]: tokens appended to slot i. Returns the last hidden state of each slot."""
        B, n = len(slots), max(map(len, toks))
        ids = torch.zeros(B, n, dtype=torch.long)
        pos = torch.zeros(B, n, dtype=torch.long)
        for b, (s, t) in enumerate(zip(slots, toks)):
            ids[b, :len(t)] = torch.tensor(t)
            pos[b] = torch.arange(n) + len(self.written[s])
        assert int(pos.max()) < self.maxlen
        tot = int(pos.max()) + 1
        mask = torch.arange(tot)[None, None, :] <= pos[:, :, None]
        g = self.nh // self.nk
        mask = mask[:, None, None].expand(B, 1, g, n, tot).reshape(B, 1, g * n, tot)
        cos, sin = self.cos[pos][:, None], self.sin[pos][:, None]
        si = torch.tensor(slots)
        x = F.embedding(ids, self.emb)

        def rope(t):
            h = t.shape[-1] // 2
            return t * cos + torch.cat((-t[..., h:], t[..., :h]), -1) * sin
        for l, (q_, k_, v_, o_, g_, u_, d_, n1, n2) in enumerate(self.layers):
            y = self._rms(x, n1)
            q = rope(F.linear(y, q_).view(B, n, self.nh, self.hd).transpose(1, 2))
            k = rope(F.linear(y, k_).view(B, n, self.nk, self.hd).transpose(1, 2))
            v = F.linear(y, v_).view(B, n, self.nk, self.hd).transpose(1, 2)
            for b, s in enumerate(slots):
                a = len(self.written[s])
                self.K[l][s, :, a:a + n] = k[b]
                self.V[l][s, :, a:a + n] = v[b]
            q = q.reshape(B, self.nk, g * n, self.hd)
            o = F.scaled_dot_product_attention(q, self.K[l][si, :, :tot], self.V[l][si, :, :tot], attn_mask=mask)
            o = o.reshape(B, self.nh, n, self.hd).transpose(1, 2).reshape(B, n, -1)
            x = x + F.linear(o, o_)
            y = self._rms(x, n2)
            x = x + F.linear(F.silu(F.linear(y, g_)) * F.linear(y, u_), d_)
        self.forwards += 1
        self.slot_forwards += B
        for s, t in zip(slots, toks):
            self.written[s] = self.written[s] + list(t)
        return torch.stack([self._rms(x[b, len(t) - 1], self.norm_w) for b, t in enumerate(toks)])

    @torch.inference_mode()
    def logits(self, reqs):
        """reqs: list of (slot, tokens, allowed ids) -> restricted float64 logits after `tokens`."""
        todo = []
        for s, t, _ in reqs:
            w = self.written[s]
            k = 0
            if len(t) > len(w) and t[:len(w)] == w:
                k = len(w)
            else:
                while k < len(w) and k < len(t) - 1 and w[k] == t[k]:
                    k += 1
            self.written[s] = list(t[:k])
            todo.append(list(t[k:]))
        h = [None] * len(reqs)
        small = [i for i, t in enumerate(todo) if len(t) <= 12]
        for i in range(len(reqs)):
            if i not in small:  # prefill alone, in chunks
                for a in range(0, len(todo[i]), 512):
                    h[i] = self._fwd([reqs[i][0]], [todo[i][a:a + 512]])[0]
        if small:
            r = self._fwd([reqs[i][0] for i in small], [todo[i] for i in small])
            for j, i in enumerate(small):
                h[i] = r[j]
        return [(self.head[torch.tensor(a)] @ x).double().cpu().numpy() for x, (_, _, a) in zip(h, reqs)]


if __name__ == "__main__":  # exactness check against HF
    torch.set_num_threads(10)
    tok, hf = load_hf()
    e = Engine(hf, 4, 1500)
    rng = np.random.default_rng(0)
    text = "".join(f"1x2 ({a},{b},{c})\n" for a, b, c in rng.integers(0, 20, (70, 3)))
    ids = tok.encode("Create a LEGO model of the input.\n" + text)
    allowed = list(range(0, 128000, 997))
    with torch.inference_mode():
        ref = hf(input_ids=torch.tensor([ids])).logits[0].double().numpy()
    worst = 0
    seqs = [ids[:300], ids[:301], ids[:150], ids[:640]]
    for s, t in zip(range(4), seqs):
        out = e.logits([(s, t, allowed)])
        worst = max(worst, abs(out[0] - ref[len(t) - 1, allowed]).max())
    for step in range(30):  # batched, with rollback and divergent branches
        L = [int(rng.integers(100, 690)) for _ in range(4)]
        L = [min(len(ids) - 1, max(2, len(e.written[s]) + int(rng.integers(-8, 9)))) for s in range(4)]
        if step % 5 == 0:
            e.logits([(s, ids[:L[s]] + [16, 87, 17], allowed) for s in range(4)])
        out = e.logits([(s, ids[:L[s]], allowed) for s in range(4)])
        worst = max([worst] + [abs(o - ref[n - 1, allowed]).max() for o, n in zip(out, L)])
    print("max abs logit error vs HF", worst)
