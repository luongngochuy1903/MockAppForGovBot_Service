r"""Browser smoke test for Học tập nghị quyết. Server on :8001 with a scratch DB (see e2e_smoke.py)."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8001"
shots = Path(sys.argv[1] if len(sys.argv) > 1 else "shots"); shots.mkdir(exist_ok=True, parents=True)

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True)
    p = b.new_context(viewport={"width": 700, "height": 900}).new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(BASE); p.fill("#lg_u", "dangvien"); p.click("[data-act=login]"); p.wait_for_selector(".cta")
    p.click(".tile >> text=Học tập nghị quyết"); p.wait_for_selector("#rlist .mc")
    n_all = p.locator(".mc").count(); assert n_all == 6, n_all
    p.screenshot(path=shots / "r01_list.png")
    # accent-less, case-insensitive search
    p.fill("#rq", "NGHI QUYET 18"); p.wait_for_function("document.querySelectorAll('.mc').length==1")
    p.fill("#rq", "zzz"); p.wait_for_function("document.querySelectorAll('.mc').length==0"); p.fill("#rq", "")
    p.wait_for_function("document.querySelectorAll('.mc').length==6")
    # filter sheet
    p.click("[data-act=resFilter]"); p.wait_for_selector("#rf_status"); p.screenshot(path=shots / "r02_filter.png")
    p.select_option("#rf_status", "ended"); p.click("[data-act=resFilterApply]")
    p.wait_for_function("document.querySelectorAll('.mc').length==2"); assert p.locator(".filt.on").count() == 1
    p.click("[data-act=resFilter]"); p.click("[data-act=resFilterReset]")
    p.wait_for_function("document.querySelectorAll('.mc').length==6")
    p.click("[data-act=resFilter]"); p.select_option("#rf_status", "ongoing"); p.select_option("#rf_done", "todo")
    p.click("[data-act=resFilterApply]"); p.wait_for_function("document.querySelectorAll('.mc').length==2")
    # documents dialog
    p.click(".mc [data-act=resDocs] >> nth=0"); p.wait_for_selector(".dlg .file"); p.screenshot(path=shots / "r03_docs.png")
    p.click("[data-act=dlgclose] >> nth=-1")
    # detail + complete
    p.click(".mc-h >> text=HTNQ cấp cơ sở"); p.wait_for_selector("[data-act=resDone]"); p.screenshot(path=shots / "r04_detail.png")
    p.click("#playBtn"); p.wait_for_timeout(600); p.click("#playBtn")          # read-aloud toggles without errors
    p.click("[data-act=resDone]"); p.wait_for_selector("text=Hoàn thành học tập nghị quyết thành công")
    assert p.locator("[data-act=resDone]").count() == 0 and p.locator(".chip.go", has_text="Hoàn thành").count() == 1
    p.screenshot(path=shots / "r05_done.png")
    p.click(".hdr .back"); p.wait_for_selector(".mc")
    p.click("[data-act=resFilter]"); p.select_option("#rf_status", ""); p.select_option("#rf_done", "done"); p.click("[data-act=resFilterApply]")
    p.wait_for_function("document.querySelectorAll('.mc').length==3")  # HTNQ mới, chuyên đề + the one just completed (status filter cleared)
    p.click(".hdr .back"); p.wait_for_selector(".cta")
    b.close()
print("JS errors:", errs or "none")
