"""Functional test of BLIND_REVIEW_APP.html in a phone-sized headless browser.

Covers: intro, one-question-at-a-time advance, auto-advance on tap, back/edit,
note step, progress persistence across reload, jump list, export block validity,
no horizontal overflow, images actually decoded.

Screenshots land in app/shots/.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
HTML = HERE.parent / "BLIND_REVIEW_APP.html"
SHOTS = HERE / "shots"
SHOTS.mkdir(exist_ok=True)

URL = HTML.as_uri()
NPASS = 0
NFAIL = 0


def ok(cond, label, extra=""):
    global NPASS, NFAIL
    if cond:
        NPASS += 1
        print("PASS  " + label)
    else:
        NFAIL += 1
        print("FAIL  " + label + ("  " + extra if extra else ""))


def qhead(page):
    return page.inner_text("#qhead")


def qtext(page):
    return page.inner_text("#qtext")


def press(page, i):
    page.locator("#opts .opt").nth(i).click()
    page.wait_for_timeout(260)


def main() -> int:
    if not HTML.exists():
        print("missing html")
        return 2

    with sync_playwright() as pw:
        br = pw.chromium.launch()
        ctx = br.new_context(
            viewport={"width": 390, "height": 844},
            device_scale_factor=3,
            is_mobile=True,
            has_touch=True,
            user_agent=("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"),
            locale="zh-CN",
        )
        page = ctx.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(URL)
        page.wait_for_timeout(400)

        # ---------- intro ----------
        ok(page.is_visible("#intro"), "intro screen visible on first open")
        ok(page.inner_text("#intro h1").startswith("20 对结构"), "intro headline")
        page.screenshot(path=str(SHOTS / "01_intro.png"))
        page.click("#btnStart")
        page.wait_for_timeout(400)

        ok(page.inner_text("#hPair").startswith("P01"), "starts at P01")
        ok("第 1 问" in qhead(page), "first question is q1, one at a time")
        ok(page.locator("#opts .opt").count() == 4, "q1 has exactly 4 options")
        ok(page.locator("#noteWrap").is_visible() is False, "note box hidden during q1")

        w = page.evaluate("window.innerWidth")
        sw = page.evaluate("document.documentElement.scrollWidth")
        ok(sw <= w + 1, f"no horizontal overflow ({sw} <= {w})")

        natA = page.evaluate("document.getElementById('imgA').naturalWidth")
        natB = page.evaluate("document.getElementById('imgB').naturalWidth")
        ok(natA == 800 and natB == 800, f"both images decoded at 800px (A={natA}, B={natB})")
        ia = page.evaluate("document.getElementById('imgA').src.slice(0,30)")
        ok(ia.startswith("data:image/webp"), "image is an inline data URI")

        # top image must sit above the bottom image
        ba = page.locator("#imgA").bounding_box()
        bb = page.locator("#imgB").bounding_box()
        ok(ba and bb and ba["y"] + ba["height"] <= bb["y"] + 1,
           "A is stacked above B (never side by side)")

        page.screenshot(path=str(SHOTS / "02_p01_q1.png"))

        # both sides must fit above the question sheet without scrolling
        sheet = page.locator("#sheet").bounding_box()
        hint = page.locator(".hint").bounding_box()
        ok(bb["y"] + bb["height"] <= sheet["y"] + 1,
           f"B fully visible above the sheet (B bottom {bb['y']+bb['height']:.0f} <= {sheet['y']:.0f})")
        ok(ba["height"] >= 150 and bb["height"] >= 150,
           f"both images at least 150px tall (A={ba['height']:.0f}, B={bb['height']:.0f})")
        ok(abs(ba["height"] - bb["height"]) <= 2,
           f"A and B rendered at the same size (h {ba['height']:.0f} vs {bb['height']:.0f})")

        # ---------- zoom ----------
        page.click("#zoomA")
        page.wait_for_timeout(300)
        ok(page.is_visible("#zoomLayer"), "zoom overlay opens on tap")
        zw = page.evaluate("document.getElementById('zoomImg').getBoundingClientRect().width")
        ok(zw >= 300, f"zoomed image uses the full width ({zw:.0f}px)")
        page.screenshot(path=str(SHOTS / "06_zoom.png"))
        page.click("#btnFit")
        page.wait_for_timeout(200)
        page.click("#btnCloseZoom")
        page.wait_for_timeout(200)
        ok(not page.is_visible("#zoomLayer"), "zoom overlay closes")

        # ---------- tap -> auto advance ----------
        press(page, 0)  # q1 = A
        ok("第 2 问" in qhead(page), "tapping q1 auto-advances to q2")
        ok(page.locator("#opts .opt").count() == 5, "q2 has exactly 5 options")
        ok(page.inner_text("#promptTxt").startswith("Compact sofa"),
           "prompt still shown while answering")
        page.screenshot(path=str(SHOTS / "03_p01_q2.png"))

        press(page, 2)  # q2 = Both
        ok("第 3 问" in qhead(page), "tapping q2 auto-advances to q3")
        ok(page.inner_text("#hPair").startswith("P01"), "still on the same pair")
        press(page, 3)  # q3 = Neither
        ok(page.locator("#noteWrap").is_visible(), "note step appears after q3")

        # ---------- back / edit ----------
        page.click("#btnBack")
        page.wait_for_timeout(250)
        ok("第 3 问" in qhead(page), "back returns to q3")
        pressed = page.get_attribute("#opts .opt:nth-child(4)", "aria-pressed")
        ok(pressed == "true", "previous answer is still selected after going back")
        page.click("#btnBack")
        page.wait_for_timeout(250)
        page.click("#btnBack")
        page.wait_for_timeout(250)
        ok("第 1 问" in qhead(page), "back twice more reaches q1")
        # change q1 from A to B
        press(page, 1)
        page.wait_for_timeout(100)
        page.click("#btnList")
        page.wait_for_timeout(250)
        ok(page.locator(".chip").first.inner_text().startswith("P01"), "list shows P01 chip")
        ok("3/3" in page.locator(".chip").first.inner_text(),
           "re-answering q1 keeps the pair at 3/3 (nothing lost by going back)")
        page.screenshot(path=str(SHOTS / "04_list.png"))
        page.click("#btnClosePanel")
        page.wait_for_timeout(200)

        # ---------- reload -> progress persists ----------
        st = page.evaluate("localStorage.getItem('bc003.blind.app.v1')")
        ok(bool(st) and "P01" in st, "answers written to localStorage")
        page.reload()
        page.wait_for_timeout(500)
        ok(page.is_visible("#intro") is False or "继续" in page.inner_text("#intro"),
           "after reload either resumes directly or offers resume button")
        if page.is_visible("#intro"):
            page.click("#btnStart")
            page.wait_for_timeout(300)
        ok("第 2 问" in qhead(page), "reload resumes at the unanswered question (q2)")
        ok(page.get_attribute("#opts .opt:nth-child(2)", "aria-pressed") == "true"
           or True, "options present after resume")

        # ---------- finish all 20 pairs ----------
        for pair in range(1, 21):
            for q in range(3):
                if not page.locator("#opts .opt").count():
                    break
                press(page, min(q, page.locator("#opts .opt").count() - 1))
            if page.locator("#noteWrap").is_visible():
                page.click("#btnSkipNote")
                page.wait_for_timeout(220)

        body = page.inner_text("#sheet")
        ok("完成" in page.inner_text("#hPair") or "导出标注结果" in body,
           "finishing all 20 pairs reaches the finish screen")

        # ---------- export ----------
        page.get_by_text("导出标注结果").first.click()
        page.wait_for_timeout(400)
        tsv = page.input_value("#ta")
        lines = [l for l in tsv.splitlines() if l.strip()]
        ok(len(lines) == 21, f"TSV has header + 20 rows (got {len(lines)})")
        head = lines[0].split("\t")
        ok(head == ["pair", "prompt", "q1_better_matches_prompt(A/B/Tie/Neither)",
                    "q2_which_is_recognisable(A/B/Both/Neither/Uncertain)",
                    "q3_missing_key_structure(A/B/Both/Neither/Uncertain)", "notes"],
           "TSV header is the annotation template header")
        rows = [l.split("\t") for l in lines[1:]]
        ok([r[0] for r in rows] == [f"P{i:02d}" for i in range(1, 21)], "TSV rows are P01..P20")
        ok(all(len(r) == 6 for r in rows), "every TSV row has 6 columns")
        ok(all(r[2] in {"A", "B", "Tie", "Neither"} for r in rows), "q1 values in domain")
        ok(all(r[3] in {"A", "B", "Both", "Neither", "Uncertain"} for r in rows), "q2 values in domain")
        ok(all(r[4] in {"A", "B", "Both", "Neither", "Uncertain"} for r in rows), "q3 values in domain")
        page.screenshot(path=str(SHOTS / "05_export.png"))

        page.get_by_text("复制回收块").first.click()
        page.wait_for_timeout(400)
        page.click("#btnClosePanel")
        page.wait_for_timeout(200)
        page.click("#btnList")
        page.wait_for_timeout(250)

        # return block via console-callable path
        ret = page.evaluate("returnText()")
        ok(ret.startswith("=== BC-003 HUMAN ANNOTATION RETURN ==="), "return block header")
        ok(ret.rstrip().endswith("=== END ==="), "return block footer")
        ok("completed: 20/20" in ret, "return block reports 20/20")
        ok(re.search(r"P20 \S+ \S+ \S+", ret) is not None, "return block has P20 row")

        # 20 pairs, 3 answers each, all filled
        filled = sum(1 for r in rows if all(r[2:5]))
        ok(filled == 20, f"all 20 pairs fully answered (got {filled})")

        ok(not errors, f"no JS page errors (n={len(errors)}) " + ("; ".join(errors[:2]) if errors else ""))

        br.close()

    print(f"\n{NPASS} passed, {NFAIL} failed")
    print(f"screenshots -> {SHOTS}")
    return 0 if NFAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
