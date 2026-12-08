"""8 unresolved of gurobi100: one process each, wait up to 150 s (solver's own limit 120 s); runtime recorded so <=30 s is readable off."""
import json,sys,time,multiprocessing as mp
from pathlib import Path
D=Path(__file__).parent;sys.path.insert(0,str(D.parent))
from gurobi_recheck import work
if __name__=="__main__":
    T={r["sid"]:r["text"] for r in json.load(open(D/"train_rows.json"))};o=[]
    for r in [r for r in json.load(open(D/"gurobi100.json")) if r["failure"]=="timeout"]:
        q=mp.Queue();p=mp.Process(target=work,args=(T[r["sid"]],q));p.start();q.get(timeout=120)
        try:x=q.get(timeout=150)
        except Exception:x={"ok":False,"failure":"timeout150","runtime":150.}
        p.kill();p.join();x.update(sid=r["sid"],cls=r["cls"],n=r["n"]);o.append(x);print(r["cls"],r["n"],x["ok"],x["failure"],round(x["runtime"],1),flush=True);json.dump(o,open(D/"gurobi100_recheck.json","w"))
