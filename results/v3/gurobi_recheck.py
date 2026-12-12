"""Re-solve every item marked 'timeout' or with runtime > 30 s: one fresh process per item, 30 s limit starting when the
worker reports ready (imports and queueing excluded). Original gurobi.json is kept; merged result -> gurobi_v2.json.
Run only when the machine is otherwise idle."""
import json, sys, time, multiprocessing as mp
from pathlib import Path
O = Path(__file__).parent; R = O.parents[1]; sys.path.insert(0, str(R)); sys.path.insert(0, str(O))
def work(raw, q):
    from brickexp.checker import check, gurobi_available
    gurobi_available(); q.put("ready"); t = time.time(); x = check(raw or "", use_gurobi=True)
    q.put({"ok": bool(x.ok), "failure": x.failure, "runtime": time.time() - t})
def one(raw):
    q = mp.Queue(); p = mp.Process(target=work, args=(raw, q)); p.start()
    try:
        q.get(timeout=120)
        try: return q.get(timeout=30)
        except Exception: return {"ok": False, "failure": "timeout", "runtime": 30.0}
    except Exception: return {"ok": False, "failure": "checker_error", "runtime": None}
    finally:
        p.kill(); p.join()
if __name__ == "__main__":
    from pipeline import outputs
    G = json.load(open(O / "gurobi.json")); raw = dict(outputs())
    todo = [k for k, v in G.items() if v["failure"] == "timeout" or v["runtime"] > 30]
    P = O / "gurobi_recheck.json"; N = json.load(open(P)) if P.exists() else {}
    print(len(todo), "to recheck", flush=True)
    for k in todo:
        if k not in N: N[k] = one(raw[k]); json.dump(N, open(P, "w"))
    json.dump({**G, **N}, open(O / "gurobi_v2.json", "w"))
    print("done; timeouts", sum(v["failure"] == "timeout" for v in N.values()), "errors", sum(v["failure"] == "checker_error" for v in N.values()))
