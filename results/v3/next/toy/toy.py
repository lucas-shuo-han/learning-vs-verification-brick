"""Toy environment with exact ground truth: "signed-sum" sequences.
Prompt (T, k): emit L=8 signed digits (+d / -d, d=1..9) with exactly k negatives and sum == T.
  global validity  : sum == T (analogue of physical stability)
  'semantics'      : exactly k negatives (analogue of being the requested object; learned only from data)
  local verifier V : every prefix sum in [0, T]  (plausible, cheap, but UNSOUND: gold sequences may overshoot then subtract)
  completability C : exact DP - can the prefix still be completed to sum T with exactly k negatives in the remaining steps
Model: tiny transformer trained on uniformly sampled gold sequences (train prompts only); test prompts disjoint.
Arms: N free sampling | V local veto (resample) | G rollback (free sample, check at end, <=10 regens) |
      C exact completability mask | MC lookahead: estimate completability by m model rollouts and veto tokens with 0 success
Post-training: fine-tune on own samples with token-level negatives from V vs from C; evaluate unconstrained N."""
import json, random, sys, time, functools
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
torch.set_num_threads(8); random.seed(0); np.random.seed(0); torch.manual_seed(0)
L, TMAX = 8, 30
DIG = [d for d in range(-9, 10) if d]; V_TOK = len(DIG); BOS = V_TOK; NT = V_TOK + 1 + (TMAX + 1) + 5  # tokens: digits, BOS, T tokens, k tokens
tT = lambda T: V_TOK + 1 + T; tK = lambda k: V_TOK + 2 + TMAX + k


@functools.lru_cache(None)
def comp(rem, need_sum, need_neg):  # can `rem` signed digits sum to need_sum with exactly need_neg negatives
    if rem == 0: return need_sum == 0 and need_neg == 0
    if need_neg > rem or need_neg < 0: return False
    for d in range(1, 10):
        if need_neg > 0 and comp(rem - 1, need_sum + d, need_neg - 1): return True
        if need_neg < rem and comp(rem - 1, need_sum - d, need_neg): return True
    return False


def sample_gold(T, k, rng):
    s, out, neg = 0, [], 0
    for i in range(L):
        opts = [d for d in DIG if comp(L - i - 1, T - s - d, k - neg - (d < 0))]
        d = rng.choice(opts); out.append(d); s += d; neg += d < 0
    return out


def local_ok(prefix, T):
    s = 0
    for d in prefix:
        s += d
        if s < 0 or s > T: return False
    return True


PROMPTS = [(T, k) for T in range(5, TMAX + 1) for k in range(0, 4) if comp(L, T, k)]
rng = random.Random(1); rng.shuffle(PROMPTS)
TEST = PROMPTS[:len(PROMPTS) // 4]; TRAIN = PROMPTS[len(PROMPTS) // 4:]


class Net(nn.Module):
    def __init__(s, d=128, h=4, n=3):
        super().__init__(); s.e = nn.Embedding(NT, d); s.p = nn.Embedding(L + 3, d)
        s.t = nn.TransformerEncoder(nn.TransformerEncoderLayer(d, h, 4 * d, 0.0, batch_first=True, norm_first=True), n); s.o = nn.Linear(d, V_TOK)
    def forward(s, x):
        n = x.shape[1]; m = torch.triu(torch.full((n, n), float('-inf')), 1)
        return s.o(s.t(s.e(x) + s.p(torch.arange(n)), mask=m))


def enc(T, k, seq): return [tT(T), tK(k), BOS] + [DIG.index(d) for d in seq]


def train(net, data, steps, lr=1e-3, neg=None, bs=256):
    opt = torch.optim.AdamW(net.parameters(), lr); net.train()
    for it in range(steps):
        b = random.sample(data, bs); x = torch.tensor([enc(*z) for z in b])
        lg = net(x[:, :-1])[:, 2:]; y = x[:, 3:]
        loss = F.cross_entropy(lg.reshape(-1, V_TOK), y.reshape(-1))
        if neg:  # unlikelihood on (prefix, bad token) pairs
            nb = random.sample(neg, bs); xn = torch.tensor([enc(T, k, p + [0])[:-1] for T, k, p, _ in nb])
            idx = torch.tensor([len(p) + 2 for _, _, p, _ in nb]); bad = torch.tensor([DIG.index(t) for *_, t in nb])
            pr = net(xn).softmax(-1)[torch.arange(bs), idx, bad]
            loss = loss + (-torch.log1p(-pr.clamp(max=1 - 1e-4))).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval(); return net


@torch.no_grad()
def probs(net, T, k, prefix):
    return net(torch.tensor([enc(T, k, prefix)]))[0, -1].softmax(-1).numpy()


@torch.no_grad()
def free_batch(net, T, k, prefixes, temp=1.0):
    """complete many prefixes freely (batched); returns full sequences"""
    seqs = [list(p) for p in prefixes]
    for i in range(L - min(len(p) for p in prefixes)):
        todo = [j for j, s in enumerate(seqs) if len(s) < L]
        if not todo: break
        n = len(seqs[todo[0]]); grp = [j for j in todo if len(seqs[j]) == n]
        x = torch.tensor([enc(T, k, seqs[j]) for j in grp]); pr = (net(x)[:, -1] / temp).softmax(-1)
        ch = torch.multinomial(pr, 1)[:, 0].tolist()
        for j, c in zip(grp, ch): seqs[j].append(DIG[c])
    return seqs


def gen(net, T, k, arm, rng, m=16):
    if arm in ('N', 'G'):
        tries = 1 if arm == 'N' else 11
        for t in range(tries):
            s = free_batch(net, T, k, [[]])[0]
            if sum(s) == T: break
        return s, t
    seq = []
    for i in range(L):
        p = probs(net, T, k, seq).copy()
        if arm == 'V': ok = [local_ok(seq + [d], T) for d in DIG]
        elif arm == 'C': ok = [comp(L - i - 1, T - sum(seq) - d, k - sum(x < 0 for x in seq) - (d < 0)) for d in DIG]
        elif arm == 'M':  # model-rollout lookahead w.r.t. the GLOBAL check only (sum==T): no oracle on semantics
            cand = [j for j in np.argsort(-p)[:6]]
            ok = [False] * V_TOK
            outs = free_batch(net, T, k, [seq + [DIG[j]] for j in cand for _ in range(m)])
            for a, j in enumerate(cand): ok[j] = any(sum(o) == T for o in outs[a * m:(a + 1) * m])
            if not any(ok): ok = [True] * V_TOK
        p = p * np.array(ok, float)
        if p.sum() == 0: p = np.ones(V_TOK) / V_TOK
        seq.append(DIG[rng.choice(V_TOK, p=p / p.sum())])
    return seq, 0


def evaluate(net, prompts, arms, reps, tag):
    rng = np.random.default_rng(0); res = {}
    for arm in arms:
        v = s_ = j = 0; per_k = {}
        for T, k in prompts:
            for _ in range(reps):
                s, _ = gen(net, T, k, arm, rng); a = sum(s) == T; b = sum(d < 0 for d in s) == k
                v += a; s_ += b; j += a and b; per_k.setdefault(k, [0, 0, 0]); per_k[k][0] += 1; per_k[k][1] += b; per_k[k][2] += a and b
        n = len(prompts) * reps
        res[arm] = {'valid': round(v / n, 3), 'semantic': round(s_ / n, 3), 'joint': round(j / n, 3),
                    'semantic_by_k': {kk: round(x[1] / x[0], 3) for kk, x in sorted(per_k.items())}}
        print(tag, arm, res[arm], flush=True)
    return res


if __name__ == '__main__':
    t0 = time.time(); out = {'train_prompts': len(TRAIN), 'test_prompts': len(TEST)}
    grng = random.Random(2); gold = [(T, k, sample_gold(T, k, grng)) for _ in range(150) for T, k in TRAIN]
    # gold-trajectory veto rate by k (computed on TRAIN gold only)
    out['gold_veto_rate_by_k'] = {k: round(np.mean([not local_ok(s, T) for T, kk, s in gold if kk == k]), 3) for k in range(4)}
    print(out, flush=True)
    net = train(Net(), gold, int(sys.argv[1]) if len(sys.argv) > 1 else 3000)
    print('trained', round(time.time() - t0), flush=True)
    torch.save(net.state_dict(), 'base.pt')
    REPS = 4
    out['decoding'] = evaluate(net, TEST, ['N', 'G', 'V', 'C', 'M'], REPS, 'base')
    # post-training on model's own samples from TRAIN prompts: token-level negatives from V vs from C
    rng = np.random.default_rng(1); negV, negC = [], []
    for T, k in TRAIN:
        for _ in range(4):
            s, _ = gen(net, T, k, 'N', rng)
            for i in range(L):
                pre, d = s[:i], s[i]
                if not local_ok(pre + [d], T) and local_ok(pre, T): negV.append((T, k, pre, d))
                if not comp(L - i - 1, T - sum(pre) - d, k - sum(x < 0 for x in pre) - (d < 0)) and comp(L - i, T - sum(pre), k - sum(x < 0 for x in pre)): negC.append((T, k, pre, d))
    out['neg_pairs'] = {'V': len(negV), 'C': len(negC)}
    for name, neg in [('postV', negV), ('postC', negC)]:
        n2 = Net(); n2.load_state_dict(torch.load('base.pt')); n2 = train(n2, gold, 600, lr=3e-4, neg=neg)
        out[name] = evaluate(n2, TEST, ['N'], REPS, name)
    out['sec'] = round(time.time() - t0)
    json.dump(out, open('toy_result.json', 'w'), indent=1); print('done', out['sec'])
