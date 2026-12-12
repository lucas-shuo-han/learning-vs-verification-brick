"""BC-001 Tasks 2-3: per-rejection events and per-step search episodes.

Writes unsupported_events.tsv, retry_episodes.tsv, feasibility_cache.json.
Classification follows PROTOCOL.md §3-§6 and was fixed before any aggregate was computed.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict

import bc001_lib as L

rows = L.load()
lab = L.label_map()
oc = L.outcome_map()

# ------------------------------------------------------------ feasibility cache
need = sorted({(r["_tag"], r["idx"], e["step"]) for r in rows for e in r["log"]
               if e["res"] not in ("ok", "eos")})
feas = {}
for r in rows:
    if r["_tag"] not in {n[0] for n in need}:
        continue
    acc_cells = []
    for e in r["log"]:
        if e["res"] == "ok":
            acc_cells.append(L.cells_of(L.parse(e["cand"])))
    # incremental occ by step
    occ = set()
    want = {n[2] for n in need if n[0] == r["_tag"] and n[1] == r["idx"]}
    if not want:
        continue
    cur = 0
    by_step = defaultdict(list)
    for e in r["log"]:
        if e["res"] == "ok":
            continue
    # rebuild: occ at step s = union of the first s accepted bricks
    for s in sorted(want):
        o = set()
        for c in acc_cells[:s]:
            o |= c
        p, nok, ntot, pfree = L.p_ok(o)
        feas[f"{r['_tag']}|{r['idx']}|{s}"] = {"p_ok": p, "n_ok": nok, "n_total": ntot,
                                              "p_free": pfree, "occ_cells": len(o)}
json.dump(feas, open(L.OUT / "feasibility_cache.json", "w", encoding="utf-8"), indent=0)

# ------------------------------------------------------------ events + episodes
EF = ["event_id", "tag", "ckpt", "seed", "idx", "label", "step", "try", "cand", "dims", "x", "y", "z",
      "cls", "next_cand", "next_res", "z_changed", "dims_changed", "xy_changed", "gap", "centroid_dist",
      "repair", "next_support", "next_is_known_bad", "ep_id", "ep_len", "ep_pos", "ep_outcome", "ep_end_reason",
      "p_ok", "p_free", "V", "S", "nbricks", "end", "fallback_reason"]
PF = ["ep_id", "tag", "ckpt", "seed", "idx", "label", "step", "n_entries", "n_unsup", "n_collision", "n_other",
      "outcome", "end_reason", "anchor_cand", "anchor_z", "accept_cand", "accept_try",
      "n_unique_cands", "n_unique_pos", "n_repeat_consec", "n_repeat_any",
      "max_gap", "max_dist", "dist_first_last", "p_ok", "p_free", "V", "S", "nbricks"]

ev_rows, ep_rows = [], []
stats = Counter()

for r in rows:
    if not r["log"]:
        continue
    sup = "nosup" not in r["_cond"]
    label = lab.get(r["structure_id"], "?")
    o = oc.get((r["_tag"], r["structure_id"]), {})
    V, S = o.get("V", ""), o.get("S", "")
    acc_cells = [L.cells_of(L.parse(e["cand"])) for e in r["log"] if e["res"] == "ok"]
    occ_by_step = {}
    for e in r["log"]:
        s = e["step"]
        if s not in occ_by_step:
            oo = set()
            for c in acc_cells[:s]:
                oo |= c
            occ_by_step[s] = oo
    eps = L.episodes(r["log"], r["end"], r["fallback_step"], r["fallback_reason"], r["n_free_lines"])
    ev_index = {}
    for ep_n, ep in enumerate(eps):
        eid = f"{r['_tag']}|{r['idx']}|{ep['step']}"
        seen_bad = set()
        positions = []
        cands = []
        dists = []
        anchor = ep["entries"][0]
        pa = L.parse(anchor["cand"])
        for k, e in enumerate(ep["entries"]):
            ev_index[(e["step"], e["try"])] = (eid, k, len(ep["entries"]), ep["outcome"], ep["end_reason"])
            seen_bad.add(e["cand"])
            hw = L.parse(e["cand"])
            cands.append(e["cand"])
            if hw:
                positions.append((hw[2], hw[3], hw[4]))
                if pa:
                    dists.append(round(L.centroid_dist(pa, hw), 3))
        # episode row
        nxt = r["log"][[i for i, x in enumerate(r["log"]) if x is ep["entries"][-1]][0] + 1] \
            if ep["entries"][-1] is not r["log"][-1] else None
        f = feas.get(eid, {})
        gaps = []
        if len(positions) > 1:
            for i in range(len(positions) - 1):
                a = (1, 1, *positions[i])
                b = (1, 1, *positions[i + 1])
                gaps.append(L.gap_between(a, b))
        rep_consec = sum(1 for i in range(len(cands) - 1) if cands[i] == cands[i + 1])
        rep_any = len(cands) - len(set(cands))
        ep_rows.append({
            "ep_id": eid, "tag": r["_tag"], "ckpt": r["_ckpt"], "seed": r["_seed"], "idx": r["idx"],
            "label": label, "step": ep["step"], "n_entries": len(ep["entries"]),
            "n_unsup": sum(1 for e in ep["entries"] if e["res"] == "unsupported"),
            "n_collision": sum(1 for e in ep["entries"] if e["res"] == "collision"),
            "n_other": sum(1 for e in ep["entries"] if e["res"] not in ("unsupported", "collision")),
            "outcome": ep["outcome"], "end_reason": ep["end_reason"] or "",
            "anchor_cand": anchor["cand"], "anchor_z": pa[4] if pa else "",
            "accept_cand": (ep["accept"] or {}).get("cand", ""),
            "accept_try": (ep["accept"] or {}).get("try", ""),
            "n_unique_cands": len(set(cands)), "n_unique_pos": len(set(positions)),
            "n_repeat_consec": rep_consec, "n_repeat_any": rep_any,
            "max_gap": max(gaps) if gaps else "", "max_dist": max(dists) if dists else "",
            "dist_first_last": dists[-1] if dists else "",
            "p_ok": round(f.get("p_ok", ""), 6) if f else "", "p_free": round(f.get("p_free", ""), 6) if f else "",
            "V": V, "S": S, "nbricks": r["n_bricks"],
        })
    # events
    for i, e in enumerate(r["log"]):
        if e["res"] != "unsupported":
            continue
        hw = L.parse(e["cand"])
        nxt = r["log"][i + 1] if i + 1 < len(r["log"]) and r["log"][i + 1]["step"] == e["step"] else None
        cls = L.classify(e["cand"], nxt["cand"] if nxt else None)
        oo = occ_by_step[e["step"]]
        pb = L.parse(nxt["cand"]) if nxt else None
        repair = next_support = ""
        if pb:
            repair = L.support_status(pb, oo)
            next_support = "supported" if repair in ("ground", "under") else "unsupported"
        known = 0
        if nxt:
            prev = [x for x in r["log"][:i + 1] if x["step"] == e["step"]]
            known = 1 if nxt["cand"] in {x["cand"] for x in prev} else 0
        info = ev_index.get((e["step"], e["try"]), ("", "", "", "", ""))
        f = feas.get(info[0], {})
        ev_rows.append({
            "event_id": f"{r['_tag']}|{r['idx']}|{e['step']}|{e['try']}",
            "tag": r["_tag"], "ckpt": r["_ckpt"], "seed": r["_seed"], "idx": r["idx"], "label": label,
            "step": e["step"], "try": e["try"], "cand": e["cand"],
            "dims": f"{hw[0]}x{hw[1]}" if hw else "", "x": hw[2] if hw else "", "y": hw[3] if hw else "",
            "z": hw[4] if hw else "",
            "cls": cls, "next_cand": nxt["cand"] if nxt else "", "next_res": nxt["res"] if nxt else "",
            "z_changed": int(bool(pb and hw and pb[4] != hw[4])),
            "dims_changed": int(bool(pb and hw and (pb[0], pb[1]) != (hw[0], hw[1]))),
            "xy_changed": int(bool(pb and hw and (pb[2], pb[3]) != (hw[2], hw[3]))),
            "gap": L.gap_between(hw, pb) if (pb and hw) else "",
            "centroid_dist": round(L.centroid_dist(hw, pb), 3) if (pb and hw) else "",
            "repair": repair, "next_support": next_support, "next_is_known_bad": known,
            "ep_id": info[0], "ep_len": info[2], "ep_pos": info[1], "ep_outcome": info[3],
            "ep_end_reason": info[4],
            "p_ok": round(f.get("p_ok", ""), 6) if f else "", "p_free": round(f.get("p_free", ""), 6) if f else "",
            "V": V, "S": S, "nbricks": r["n_bricks"], "end": r["end"],
            "fallback_reason": r["fallback_reason"] or "",
        })
        stats[cls] += 1


def write_tsv(path, cols, data):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(cols) + "\n")
        for d in data:
            fh.write("\t".join(str(d.get(c, "")).replace("\t", " ") for c in cols) + "\n")


write_tsv(L.OUT / "unsupported_events.tsv", EF, ev_rows)
write_tsv(L.OUT / "retry_episodes.tsv", PF, ep_rows)
print("events", len(ev_rows), "episodes", len(ep_rows))
print("classes", dict(stats), "sum", sum(stats.values()))
print("class share", {k: round(v / len(ev_rows), 4) for k, v in stats.most_common()})
