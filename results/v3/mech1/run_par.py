"""Arm-parallel runner. Same Job code and output format as run.py, but each arm of each prompt is its own slot task.
First passes N/R/H/S run as four tasks; G6/G0/C/X start when H's first pass is done, SG when S's is done.
python run_par.py OUT_DIR main.jsonl=main_s0.jsonl train.jsonl=train_s0.jsonl --slots 32"""
import argparse
import json
import os
import time

from run import Job

NEED = {"N": "N", "R": "R", "H": "H", "S": "S", "G6": "H", "G0": "H", "C": "H", "X": "H", "SG": "S"}


def fp_task(job, m):
    t = time.time()
    fp = yield from job.gen([], 0, m)
    fp["wall"] = round(time.time() - t, 1)
    return fp


def arm_task(job, a, fp):
    if a in "NRHS":
        cur, tr = fp, None
    elif a == "X":
        cur, tr = yield from job.restart(fp)
    else:
        cur, tr = yield from job.rollback(fp, NEED[a], {"G6": "6", "G0": "0", "C": "c", "SG": "6"}[a])
    r = yield from job.solve(cur["bricks"])
    return {"bricks": "\n".join("%dx%d (%d,%d,%d)" % b for b in cur["bricks"]), "n": len(cur["bricks"]), "end": cur["end"],
            "props": fp["props"] + sum(t["props"] for t in (tr or [])[1:]), "nreg": len(tr) - 1 if tr else 0,
            "trace": tr, "log": cur["log"] if tr is None else None, "phys": dict(r)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--arms", default="N,R,H,S,G6,G0,C,X,SG")
    ap.add_argument("--slots", type=int, default=32)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    import torch
    from engine import Engine, load_hf
    torch.set_num_threads(a.threads)
    tok, hf = load_hf()
    if torch.cuda.is_available():
        hf = hf.to("cuda")
        torch.set_default_device("cuda")
    eng = Engine(hf, a.slots, 4400)
    arms = a.arms.split(",")
    P = {}  # sid -> state
    queue = []  # (sid, kind, name)
    for spec in a.files:
        src, out = spec.split("=")
        done = {json.loads(l)["structure_id"] for l in open(out, encoding="utf-8")} if os.path.exists(out) else set()
        for rec in map(json.loads, open(src, encoding="utf-8")):
            sid = rec["structure_id"]
            if sid in done or sid in P:
                continue
            P[sid] = {"rec": rec, "out": out, "fp": {}, "arms": {}, "t0": None}
            for m in "NRHS":
                if any(NEED[x] == m for x in arms):
                    queue.append((sid, "fp", m))
    print("todo prompts", len(P), "tasks", len(queue), flush=True)
    from solvepool import SolvePool
    pool = SolvePool(int(os.environ.get("MECH_SOLVERS", "2")))
    slots, t0, last, nd = [None] * a.slots, time.time(), time.time(), 0

    def finish(sid, kind, name, val):
        nonlocal nd
        st = P[sid]
        if kind == "fp":
            st["fp"][name] = val
            for x in arms:
                if NEED[x] == name:
                    queue.insert(0, (sid, "arm", x))
            return
        st["arms"][name] = val
        if len(st["arms"]) == len(arms):
            rec = st["rec"]
            o = {"structure_id": sid, "caption": rec["caption"], "label": rec["label"], "n_ref": rec["n_ref"], "h_ref": rec["h_ref"],
                 "seed": a.seed, "arms": {x: st["arms"][x] for x in arms}}
            with open(st["out"], "a", encoding="utf-8") as f:
                f.write(json.dumps(o) + "\n")
            nd += 1
            print(nd, round(time.time() - t0), os.path.basename(st["out"]), rec["caption"][:35],
                  {k: (v["n"], v["end"], v["phys"]["verdict"][:3], v["nreg"]) for k, v in o["arms"].items()}, flush=True)
            del P[sid]

    while queue or any(slots):
        L = []
        for s in range(a.slots):
            if slots[s] is None and queue:
                sid, kind, name = queue.pop(0)
                job = Job(P[sid]["rec"], a.seed, arms, tok)
                g = fp_task(job, name) if kind == "fp" else arm_task(job, name, P[sid]["fp"][NEED[name]])
                try:
                    slots[s] = [g, next(g), None, (sid, kind, name)]
                except StopIteration as e:
                    finish(sid, kind, name, e.value)
                    continue
            st = slots[s]
            if st is None:
                continue
            if st[1][0] == "P":
                if st[2] is None:
                    st[2] = pool.submit(st[1][1])
                if st[2].done():
                    res, st[2] = st[2].result(), None
                    try:
                        st[1] = st[0].send(res)
                    except StopIteration as e:
                        finish(*st[3], e.value)
                        slots[s] = None
                        continue
            if st[1][0] == "L":
                L.append((s, st[1][1], st[1][2]))
        if not L:
            time.sleep(.02)
        for (s, _, _), lg in zip(L, eng.logits(L) if L else []):
            st = slots[s]
            try:
                st[1] = st[0].send(lg)
            except StopIteration as e:
                finish(*st[3], e.value)
                slots[s] = None
        if time.time() - last > 60:
            last = time.time()
            busy = sum(1 for x in slots if x)
            print("  ..", round(last - t0), "s fwd", eng.forwards, "slot-fwd", eng.slot_forwards, "busy", busy,
                  "solving", sum(1 for x in slots if x and x[1][0] == "P"), "queue", len(queue), "kills", pool.kills, flush=True)


if __name__ == "__main__":
    main()
