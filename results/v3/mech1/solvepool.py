"""Solver workers with a watchdog. A ProcessPoolExecutor worker was seen hanging with no CPU use (pilot, 15:13-15:42),
so every task has a deadline; a hung worker is killed and the task retried. Disk cache makes reruns cheap."""
import hashlib
import json
import multiprocessing as mp
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import phys

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("MECH_CACHE") or os.path.join(HERE, "solve_cache.jsonl")
DEADLINES = (180, 600, 2400)


def worker(conn):
    while True:
        t = conn.recv()
        phys._init()  # fresh environment per solve: no token outlives one task
        try:
            r = phys.solve(t)
        except Exception as e:  # noqa: BLE001
            r = {"verdict": "INDETERMINATE", "reason": "exception", "err": f"{type(e).__name__}: {e}"[:200]}
        phys.ENV.close()
        conn.send(r)


class SolvePool:
    def __init__(self, n=4):
        self.ex, self.loc, self.lock = ThreadPoolExecutor(n), threading.local(), threading.Lock()
        self.cache, self.kills = {}, 0
        if os.path.exists(CACHE):
            for l in open(CACHE, encoding="utf-8"):
                k, r = json.loads(l)
                self.cache[k] = r

    def _spawn(self):
        a, b = mp.Pipe()
        p = mp.Process(target=worker, args=(b,), daemon=True)
        p.start()
        self.loc.w = (p, a)

    def _run(self, text):
        k = hashlib.sha256(text.encode()).hexdigest()[:24]
        if k in self.cache:
            return self.cache[k]
        r = None
        for d in DEADLINES:
            if not hasattr(self.loc, "w"):
                self._spawn()
            p, a = self.loc.w
            try:
                a.send(text)
                if a.poll(d):
                    r = a.recv()
                    break
            except (EOFError, OSError):
                pass
            p.kill()
            del self.loc.w
            self.kills += 1
            print("  watchdog: killed solver after", d, "s;", text.count("\n") + 1, "bricks", flush=True)
        if r is None:
            r = {"verdict": "INDETERMINATE", "reason": "watchdog"}
        with self.lock:
            self.cache[k] = r
            with open(CACHE, "a", encoding="utf-8") as f:
                f.write(json.dumps([k, r]) + "\n")
        return r

    def submit(self, text):
        return self.ex.submit(self._run, text)
