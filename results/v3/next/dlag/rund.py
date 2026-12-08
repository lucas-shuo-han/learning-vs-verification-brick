"""Delayed-verification decoding (arm D<h>) for official BrickGPT. No physics solver in the loop.
Same proposal machinery, common random numbers and rejection/heat rules as MECH-1 arm H, so D is bit-identical to H
until the first delayed check fails. Check: when the first brick of a new top layer m+1 is about to be accepted, every
brick at layers <= m-h must be ground-connected (stud overlap). At EOS: every brick must be ground-connected.
On failure: cut the sequence just before the earliest offending brick and regenerate from there (new random stream).
After KD failures: drop offending bricks and continue. Lag h is fixed from gold TRAIN-split statistics (h=2).
python rund.py PROMPTS.jsonl OUT.jsonl --lag 2 --slots 32"""
import argparse, hashlib, json, os, sys, time, types
sys.modules.setdefault('phys', types.ModuleType('phys'))
import run
from run import Job, cells, check, rng_u, txt, MAXB, CAP
KD = 20


def grounded(br):
    owner = {}
    for k, b in enumerate(br):
        for p in cells(b): owner[p] = k
    g = {k for k, b in enumerate(br) if b[4] == 0}; st = list(g)
    while st:
        k = st.pop()
        for i, j, z in cells(br[k]):
            for dz in (-1, 1):
                o = owner.get((i, j, z + dz))
                if o is not None and o not in g: g.add(o); st.append(o)
    return g


class DJob(Job):
    def dgen(self, start, attempt, lag):
        br = list(start); occ = set(p for b in br for p in cells(b))
        base = list(self.head) + [t for b in br for t in self.btok(b)]
        props, end, fail = 0, 'max_bricks', None
        while len(br) < MAXB:
            pk = hashlib.md5(str(br).encode()).hexdigest(); node = self.memo.setdefault(pk, {})
            T, seen, n, e = 0.6, {}, 0, None
            while True:
                b, lp = yield from self.step(base, node, rng_u(self.rec['structure_id'], self.seed, attempt, len(br), n), T)
                n += 1
                if b is None: break
                e = check(b, occ, False)
                if e is None: break
                if b in seen: T = min(2.0, T + 0.01)
                seen[b] = 1
                if n > CAP: break
            props += n
            self.memo = {pk: node} if len(self.memo) > 3000 else self.memo
            top = max((x[4] for x in br), default=-1)
            if b is None or (e is None and b[4] > top):
                lim = top - lag if b is not None else 10 ** 6
                g = grounded(br)
                bad = [k for k, x in enumerate(br) if x[4] <= lim and k not in g]
                if bad:
                    fail = bad; end = 'delayed_fail'; break
            if b is None: end = 'eos'; break
            if e is not None: end = 'exhausted'; break
            br.append(b); occ.update(cells(b)); base += self.btok(b)
        return {'bricks': br, 'end': end, 'props': props, 'bad': fail}

    def delayed(self, lag):
        cur = yield from self.dgen([], 0, lag); props, ncut, ndrop, first_cut = cur['props'], 0, 0, None
        while cur['end'] == 'delayed_fail':
            bad = cur['bad']
            if ncut < KD:
                keep = cur['bricks'][:min(bad)]; ncut += 1
                first_cut = first_cut if first_cut is not None else min(bad)
            else:
                bs = set(bad); keep = [x for k, x in enumerate(cur['bricks']) if k not in bs]; ndrop += len(bad)
            cur = yield from self.dgen(keep, f'd{ncut}.{ndrop}', lag); props += cur['props']
        return {'bricks': '\n'.join(map(txt, cur['bricks'])), 'n': len(cur['bricks']), 'end': cur['end'], 'props': props,
                'ncut': ncut, 'ndrop': ndrop, 'first_cut': first_cut}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('prompts'); ap.add_argument('out')
    ap.add_argument('--seed', type=int, default=0); ap.add_argument('--lag', type=int, default=2)
    ap.add_argument('--slots', type=int, default=32); ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    import torch
    from engine import Engine, load_hf
    tok, hf = load_hf()
    if torch.cuda.is_available(): hf = hf.to('cuda'); torch.set_default_device('cuda')
    eng = Engine(hf, a.slots, 4400)
    done = {json.loads(l)['structure_id'] for l in open(a.out, encoding='utf-8')} if os.path.exists(a.out) else set()
    todo = [r for r in map(json.loads, open(a.prompts, encoding='utf-8')) if r['structure_id'] not in done]
    if a.limit: todo = todo[:a.limit]
    print('todo', len(todo), flush=True)
    slots, t0, nd = [None] * a.slots, time.time(), 0
    while todo or any(slots):
        L = []
        for s in range(a.slots):
            if slots[s] is None and todo:
                rec = todo.pop(0); g = DJob(rec, a.seed, ['D'], tok).delayed(a.lag)
                try: slots[s] = [g, next(g), rec]
                except StopIteration as e: slots[s] = None; continue
            if slots[s] is not None: L.append((s, slots[s][1][1], slots[s][1][2]))
        if not L: break
        for (s, _, _), lg in zip(L, eng.logits(L)):
            try: slots[s][1] = slots[s][0].send(lg)
            except StopIteration as e:
                rec = slots[s][2]; nd += 1
                o = {'structure_id': rec['structure_id'], 'caption': rec['caption'], 'label': rec['label'], 'seed': a.seed, 'lag': a.lag, 'D': e.value}
                with open(a.out, 'a', encoding='utf-8') as f: f.write(json.dumps(o) + '\n')
                print(nd, round(time.time() - t0), rec['caption'][:30], e.value['n'], e.value['end'], e.value['ncut'], e.value['ndrop'], flush=True)
                slots[s] = None


if __name__ == '__main__':
    main()
