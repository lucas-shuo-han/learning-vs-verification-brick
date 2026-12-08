"""python run.py PROMPTS.jsonl OUT.jsonl --seed 0 --arms N,R,H,S,G6,G0,C,X,SG --slots 8"""
import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np

import phys

DIMS = {(1, 1), (1, 2), (1, 4), (1, 6), (1, 8), (2, 2), (2, 4), (2, 6)}
DIMS |= {(b, a) for a, b in DIMS}
CAP, MAXB, KREG = 500, 400, 10
INSTR = ('Create a LEGO model of the input. Format your response as a list of bricks: '
         '<brick dimensions> <brick position>, where the brick position is (x,y,z).\n'
         'Allowed brick dimensions are 2x4, 4x2, 2x6, 6x2, 1x2, 2x1, 1x4, 4x1, 1x6, 6x1, 1x8, 8x1, 1x1, 2x2.\n'
         'All bricks are 1 unit tall.\n\n### Input:\n')


def rng_u(*key):
    h = hashlib.sha256("|".join(map(str, key)).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little")).random(5)


def txt(b):
    return "%dx%d (%d,%d,%d)" % b


def cells(b):
    h, w, x, y, z = b
    return [(i, j, z) for i in range(x, x + h) for j in range(y, y + w)]


def check(b, occ, support):
    h, w, x, y, z = b
    if (h, w) not in DIMS:
        return "not_in_library"
    if x + h > 20 or y + w > 20 or z >= 20:
        return "out_of_bounds"
    c = cells(b)
    if any(p in occ for p in c):
        return "collision"
    if support and z and not any((i, j, z - 1) in occ for i, j, _ in c):
        return "unsupported"
    return None


class Job:
    """Generator-based worker for one (prompt, seed). Yields ('L', tokens, allowed) or ('P', text)."""

    def __init__(self, rec, seed, arms, tok):
        self.rec, self.seed, self.arms = rec, seed, arms
        m = [{"role": "system", "content": "You are a helpful assistant."}, {"role": "user", "content": INSTR + rec["caption"]}]
        self.head = tok.encode(tok.apply_chat_template(m, add_generation_prompt=True, tokenize=False), add_special_tokens=False)
        self.num = {i: tok.encode(str(i), add_special_tokens=False)[0] for i in range(21)}
        self.x, self.op, self.cm, self.cl = (tok.encode(s, add_special_tokens=False)[0] for s in ("x", " (", ",", ")\n"))
        self.eos = tok.eos_token_id
        self.memo, self.ph = {}, {}

    def btok(self, b):
        n = self.num
        return [n[b[0]], self.x, n[b[1]], self.op, n[b[2]], self.cm, n[b[3]], self.cm, n[b[4]], self.cl]

    def solve(self, bricks):
        t = "\n".join(map(txt, bricks))
        if t not in self.ph:
            self.ph[t] = yield ("P", t)
        return self.ph[t]

    def step(self, base, node, u, T):
        """One proposal. node: trie {digits: logits} at this prefix. Returns (brick or None for EOS, logprob at T=0.6)."""
        d, lp = (), 0.0
        for k in range(5):
            if d not in node:
                t = list(base)
                for j, v in enumerate(d):
                    t += [self.num[v], (self.x, self.op, self.cm, self.cm)[j]]
                al = [self.num[i] for i in (range(1, 9) if k < 2 else range(20))] + ([self.eos] if k == 0 else [])
                node[d] = yield ("L", t, al)
            lg = node[d]
            p = np.exp((lg - lg.max()) / T)
            i = min(int(np.searchsorted(np.cumsum(p / p.sum()), u[k], side="right")), len(p) - 1)
            q = lg / 0.6
            lp += float(q[i] - np.logaddexp.reduce(q))
            if k == 0 and i == 8:
                return None, lp
            d += (i + 1 if k < 2 else i,)
        return d, lp

    def gen(self, start, attempt, mode):
        rej, heat, sup = mode != "N", mode in "HS", mode == "S"
        br = list(start)
        occ = set(p for b in br for p in cells(b))
        base = list(self.head) + [t for b in br for t in self.btok(b)]
        log, props, end = [], 0, "max_bricks"
        while len(br) < MAXB:
            pk = hashlib.md5(str(br).encode()).hexdigest()
            node = self.memo.setdefault(pk, {})
            T, seen, n, rs, first = 0.6, {}, 0, {}, None
            while True:
                b, lp = yield from self.step(base, node, rng_u(self.rec["structure_id"], self.seed, attempt, len(br), n), T)
                n += 1
                if b is None:
                    break
                e = check(b, occ, sup)
                if e is None or not rej:
                    break
                if b in seen:
                    rs["repeat"] = rs.get("repeat", 0) + 1
                    if heat:
                        T = min(2.0, T + 0.01)
                else:
                    rs[e] = rs.get(e, 0) + 1
                seen[b] = [e, round(lp, 3), seen.get(b, [0, 0, 0])[2] + 1]
                if n > CAP:
                    break
            props += n
            if seen:
                log.append({"step": len(br), "n": n, "rs": rs, "T": round(T, 2), "acc": txt(b) if b else "EOS", "lp": round(lp, 3),
                            "rej": [[txt(k), *v] for k, v in seen.items()]})
            self.memo = {pk: node} if len(self.memo) > 3000 else self.memo
            if b is None:
                end = "eos"
                break
            if rej and e is not None:
                end = "exhausted"
                break
            if not rej and (not (b[0], b[1]) in DIMS):
                br.append(b)
                base += self.btok(b)
                continue
            br.append(b)
            occ.update(cells(b))
            base += self.btok(b)
        return {"bricks": br, "end": end, "props": props, "log": log, "start": len(start)}

    def rollback(self, first, mode, which):
        tr, cur, att = [], first, 0
        key = {"6": "bad6", "0": "bad0", "c": "badc"}[which]

        def bad(r):
            return r.get(key) if r.get("reason") == "optimal" else [0]
        while True:
            r = yield from self.solve(cur["bricks"])
            ok = r.get("reason") == "optimal" and not bad(r)
            # a structure stopped by the cap cannot continue in the official code; here it is treated as unstable
            t = {"att": att, "n": len(cur["bricks"]), "end": cur["end"], "props": cur["props"], "start": cur["start"],
                 "verdict": r["verdict"], "reason": r["reason"], "bad": bad(r)[:20], "nbad": len(bad(r)), "float": r.get("floating", [])[:20],
                 "log": cur["log"] if att else "first_pass", "bricks": "\n".join(map(txt, cur["bricks"]))}
            tr.append(t)
            if (ok and cur["end"] == "eos") or att == KREG:
                return cur, tr
            keep = cur["bricks"]
            nsolve = 0
            while True:  # as official: cut at the first unstable brick, repeat until stable
                if not keep:
                    break
                r = yield from self.solve(keep)
                nsolve += 1
                b_ = bad(r)
                if not b_ and r.get("reason") == "optimal":
                    break
                keep = keep[:b_[0]] if b_ else keep[:-1]
            if cur["end"] == "exhausted" and len(keep) == len(cur["bricks"]):
                keep = keep[:-1]
            t["kept"], t["nsolve"] = len(keep), nsolve
            att += 1
            cur = yield from self.gen(keep, att, mode)

    def restart(self, first):
        tr, cur, att = [], first, 0
        while True:
            r = yield from self.solve(cur["bricks"])
            tr.append({"att": att, "n": len(cur["bricks"]), "end": cur["end"], "props": cur["props"], "start": 0, "verdict": r["verdict"],
                       "reason": r["reason"], "bricks": "\n".join(map(txt, cur["bricks"])), "kept": 0, "log": "omitted"})
            if (r["verdict"] == "STABLE" and cur["end"] == "eos") or att == KREG:
                return cur, tr
            att += 1
            cur = yield from self.gen([], f"x{att}", "H")

    def main(self):
        out = {"structure_id": self.rec["structure_id"], "caption": self.rec["caption"], "label": self.rec["label"],
               "n_ref": self.rec["n_ref"], "h_ref": self.rec["h_ref"], "seed": self.seed, "arms": {}}
        fp = {}
        need = {"N": "N", "R": "R", "H": "H", "S": "S", "G6": "H", "G0": "H", "C": "H", "X": "H", "SG": "S"}
        for m in "NRHS":
            if any(need[a] == m for a in self.arms):
                t = time.time()
                fp[m] = yield from self.gen([], 0, m)
                fp[m]["wall"] = round(time.time() - t, 1)
        for a in self.arms:
            m = need[a]
            if a in "NRHS":
                cur, tr = fp[m], None
            elif a == "X":
                cur, tr = yield from self.restart(fp[m])
            else:
                cur, tr = yield from self.rollback(fp[m], m, {"G6": "6", "G0": "0", "C": "c", "SG": "6"}[a])
            r = yield from self.solve(cur["bricks"])
            out["arms"][a] = {"bricks": "\n".join(map(txt, cur["bricks"])), "n": len(cur["bricks"]), "end": cur["end"],
                              "props": fp[m]["props"] + sum(t["props"] for t in (tr or [])[1:]), "nreg": len(tr) - 1 if tr else 0,
                              "trace": tr, "log": cur["log"] if tr is None else None, "phys": {k: v for k, v in r.items()}}
        return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompts"), ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--arms", default="N,R,H,S,G6,G0,C,X,SG")
    ap.add_argument("--slots", type=int, default=8)
    ap.add_argument("--threads", type=int, default=10)
    a = ap.parse_args()
    import torch
    from engine import Engine, load_hf
    torch.set_num_threads(a.threads)
    tok, hf = load_hf()
    if torch.cuda.is_available():
        hf = hf.to("cuda")
        torch.set_default_device("cuda")
    eng = Engine(hf, a.slots, 4400)
    done = set()
    if os.path.exists(a.out):
        done = {json.loads(l)["structure_id"] for l in open(a.out, encoding="utf-8")}
    todo = [r for r in map(json.loads, open(a.prompts, encoding="utf-8")) if r["structure_id"] not in done]
    print("todo", len(todo), flush=True)
    from solvepool import SolvePool
    pool = SolvePool(int(os.environ.get("MECH_SOLVERS", "4")))
    slots, t0, nd, last = [None] * a.slots, time.time(), 0, time.time()
    while todo or any(slots):
        L = []
        for s in range(a.slots):
            if slots[s] is None and todo:
                g = Job(todo.pop(0), a.seed, a.arms.split(","), tok).main()
                slots[s] = [g, next(g), None]
            if slots[s] is None:
                continue
            st = slots[s]
            send, go = None, False
            if st[1][0] == "P":
                if st[2] is None:
                    st[2] = pool.submit(st[1][1])
                elif st[2].done():
                    send, go, st[2] = st[2].result(), True, None
            if go:
                try:
                    st[1] = st[0].send(send)
                except StopIteration as e:
                    nd += 1
                    with open(a.out, "a", encoding="utf-8") as f:
                        f.write(json.dumps(e.value) + "\n")
                    print(nd, round(time.time() - t0), e.value["caption"][:40], {k: (v["n"], v["end"], v["phys"]["verdict"][:3], v["nreg"]) for k, v in e.value["arms"].items()}, flush=True)
                    slots[s] = None
                    continue
            if st[1][0] == "L":
                L.append((s, st[1][1], st[1][2]))
        if not L:
            time.sleep(.02)
        for (s, _, _), lg in zip(L, eng.logits(L) if L else []):
            slots[s][1] = slots[s][0].send(lg)
        if time.time() - last > 60:
            last = time.time()
            print("  ..", round(last - t0), "s fwd", eng.forwards, "slot-fwd", eng.slot_forwards, "wait", [s[1][1].count(chr(10)) + 1 if s and s[1][0] == "P" else 0 for s in slots], "lens", [len(w) for w in eng.written], flush=True)


if __name__ == "__main__":
    main()
