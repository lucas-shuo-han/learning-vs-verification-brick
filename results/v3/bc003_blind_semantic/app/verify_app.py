"""Independent verification of the BC-003 single-file blind-review app.

Does not trust the build script: re-reads the emitted HTML, re-parses the payload,
re-decodes every embedded image, re-checks the TSV header against the annotation
template, and re-runs the leak scans. Exits non-zero on any FAIL.
"""
from __future__ import annotations

import base64
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
BC003 = HERE.parent
HTML = BC003 / "BLIND_REVIEW_APP.html"
KEY = BC003 / "blind_key.json"
TEMPLATE_TSV = BC003 / "ANNOTATION_TEMPLATE.tsv"
BUILD_META = HERE / "app_build_meta.json"

results: list[tuple[bool, str]] = []


def check(ok: bool, label: str) -> None:
    results.append((bool(ok), label))
    print(("PASS  " if ok else "FAIL  ") + label)


def main() -> int:
    for p in (HTML, KEY, TEMPLATE_TSV, BUILD_META):
        if not p.exists():
            print(f"FAIL  missing input {p}")
            return 2

    html = HTML.read_text(encoding="utf-8")
    size = HTML.stat().st_size

    # 1. size
    check(size < 6 * 1024 * 1024, f"single file, {size/1024/1024:.2f} MB (< 6 MB)")

    # 2. payload
    m = re.search(r"var PAIRS = (\[.*?\]);\n", html, re.S)
    check(m is not None, "payload PAIRS found")
    if not m:
        return 1
    payload = json.loads(m.group(1))
    check(len(payload) == 20, f"20 pairs in payload (got {len(payload)})")

    ids = [p["id"] for p in payload]
    check(ids == [f"P{i:02d}" for i in range(1, 21)], "pair ids are P01..P20 in order")

    keys_ok = all(set(p.keys()) == {"id", "p", "a", "b"} for p in payload)
    check(keys_ok, "every pair exposes only {id, prompt, imageA, imageB}")

    # 3. prompts identical to the frozen blind key
    kp = json.loads(KEY.read_text(encoding="utf-8"))["pairs"]
    same = all(payload[i]["p"] == kp[ids[i]]["prompt"] for i in range(20))
    check(same, "all 20 prompts byte-identical to blind_key.json")

    # 4. images: 40 data URIs, each valid WebP 800x800
    n_uri = len(re.findall(r"data:image/webp;base64,", html))
    check(n_uri == 40, f"40 embedded WebP data URIs (got {n_uri})")
    check('src="http' not in html and "src='http" not in html, "no remote img src")
    check("http://" not in html and "https://" not in html and "file://" not in html,
          "no URL of any kind in the file")

    dims, bad, identical, total = [], 0, [], 0
    for p in payload:
        raw = []
        for side in ("a", "b"):
            uri = p[side]
            b64 = uri.split(",", 1)[1]
            data = base64.b64decode(b64, validate=True)
            total += len(data)
            try:
                im = Image.open(io.BytesIO(data))
                im.load()
                dims.append((im.format, im.size))
            except Exception:
                bad += 1
                continue
            raw.append(data)
        if len(raw) == 2 and raw[0] == raw[1]:
            identical.append(p["id"])
    check(bad == 0, f"all 40 images decode (failures: {bad})")
    check(all(f == "WEBP" and s == (800, 800) for f, s in dims),
          f"all images are WebP 800x800 (n={len(dims)})")
    check(len(identical) == 0, f"no pair has byte-identical A/B (got {identical})")

    # 5. per-pair shared crop box (same framing / same scale for A and B)
    meta = json.loads(BUILD_META.read_text(encoding="utf-8"))
    boxes = meta["pairs"]
    check(len(boxes) == 20 and all(len(b["crop_box"]) == 4 for b in boxes),
          "build meta records one crop box per pair (20)")
    check(all(b["crop_box"][2] - b["crop_box"][0] == b["crop_box"][3] - b["crop_box"][1]
              for b in boxes), "every crop box is square (identical framing for A and B)")

    # 6. leak scan on what the reviewer can actually read
    visible = re.sub(r"data:image/webp;base64,[A-Za-z0-9+/=]+", "", html)
    visible = re.sub(r"<style[^>]*>.*?</style>", "", visible, flags=re.S)
    visible = re.sub(r"<script[^>]*>.*?</script>", "", visible, flags=re.S)
    visible = re.sub(r"<[^>]+>", " ", visible)
    visible = re.sub(r"\s+", " ", visible)

    banned_visible = ["prefix", "full", "valid", "invalid", "collision", "floating",
                      "unstable", "clip", "top1", "rank", "margin", "physical",
                      "gurobi", "stability", "ep1", "ep5", "nosup",
                      "完整", "截断", "兜底", "补全", "无效", "有效", "碰撞", "悬空", "连通"]
    hits_v = [w for w in banned_visible if w.lower() in visible.lower()]
    check(not hits_v, f"no banned word in visible text (hits: {hits_v})")

    js = "".join(re.findall(r"<script[^>]*>(.*?)</script>", html, re.S))
    js_txt = re.sub(r"data:image/webp;base64,[A-Za-z0-9+/=]+", "", js)
    hits_js = [w for w in ["prefix", "full", "side_A", "side_B", "blind_key", "gurobi"]
               if w.lower() in js_txt.lower()]
    check(not hits_js, f"no banned identifier in JS, base64 stripped (hits: {hits_js})")

    uuid = re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}", html)
    check(not uuid, f"no structure uuid / sample key in file (found {len(uuid)})")

    leak_keys = [w for w in ["side_A", "side_B", "stratum", "true_label", "top1",
                             "physics", "clip_rank"] if w in js_txt or w in visible]
    check(not leak_keys, f"no ground-truth field names in file (hits: {leak_keys})")

    # each pair appears exactly once in the payload; nothing else carries pair data
    once = [p["id"] for p in payload if html.count(f'"{p["id"]}"') != 1]
    check(not once, f"each pair id occurs exactly once in the file (bad: {once})")

    # 7. answer domains
    def block(name: str) -> str:
        mm = re.search(r'\{id:"' + name + r'".*?\n  \]\}', js, re.S)
        return mm.group(0) if mm else ""

    q1 = block("q1")
    q2 = block("q2")
    q3 = block("q3")
    check(bool(q1 and q2 and q3), "question definitions q1/q2/q3 found")

    def vals(b: str) -> list[str]:
        return re.findall(r'\["([^"]+)"', b)

    v1, v2, v3 = set(vals(q1)), set(vals(q2)), set(vals(q3))
    check(v1 == {"A", "B", "Tie", "Neither"}, f"q1 domain exact: {sorted(v1)}")
    check(v2 == {"A", "B", "Both", "Neither", "Uncertain"}, f"q2 domain exact: {sorted(v2)}")
    check(v3 == {"A", "B", "Both", "Neither", "Uncertain"}, f"q3 domain exact: {sorted(v3)}")

    # 8. exported TSV header must equal the annotation template header
    tpl_head = TEMPLATE_TSV.read_text(encoding="utf-8-sig").splitlines()[0]
    want = tpl_head.split("\t")
    js_head = re.search(r"var rows = \[\[(.*?)\]\.join", js, re.S)
    check(js_head is not None, "TSV header literal found in JS")
    if js_head:
        got = re.findall(r'"([^"]*)"', js_head.group(1))
        check(got == want, f"exported TSV header == ANNOTATION_TEMPLATE header ({len(got)} cols)")

    # 9. JS parses
    node = subprocess.run(["node", "-e", "1"], capture_output=True)
    if node.returncode == 0:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
            f.write(js)
            tmp = f.name
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        check(r.returncode == 0, "JS syntax check with node --check (" +
              (r.stderr.strip().splitlines()[0] if r.returncode else "clean") + ")")
        Path(tmp).unlink(missing_ok=True)
    else:
        check(False, "node unavailable for JS syntax check")

    # 10. no leftover template placeholder
    check("__PAYLOAD__" not in html, "template placeholder fully substituted")

    # summary
    npass = sum(1 for ok, _ in results if ok)
    print(f"\n{npass}/{len(results)} checks passed")
    if total:
        print(f"embedded image bytes: {total/1024/1024:.2f} MB")
    failed = [lbl for ok, lbl in results if not ok]
    if failed:
        print("FAILED: " + " | ".join(failed))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
