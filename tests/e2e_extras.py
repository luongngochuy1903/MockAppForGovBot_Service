r"""Browser smoke test for the home grid, Đảng viên chi bộ and Lịch công tác. Server on :8001 with a scratch DB."""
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
    tiles = p.locator(".tile").all_inner_texts()
    print("tiles:", [t.strip().split("\n")[-1] for t in tiles])
    assert len(tiles) == 6 and not any("Tài liệu" in t or "Tiện ích khác" in t for t in tiles)
    p.screenshot(path=shots / "x01_home.png")
    # directory
    p.click(".tile >> text=Đảng viên chi bộ"); p.wait_for_selector(".mem")
    assert p.locator(".mem").count() == 6 and "Bí thư" in p.locator(".mem").first.inner_text()
    p.screenshot(path=shots / "x02_members.png")
    p.fill("#mbq", "PHAM thi"); p.wait_for_function("document.querySelectorAll('.mem').length==1")
    p.click(".mem"); p.wait_for_selector(".av.big"); body = p.locator(".body").inner_text()
    assert "Phạm Thị Lan" in body and "CCCD" not in body and "Ngày vào Đảng" in body
    p.screenshot(path=shots / "x03_member.png")
    p.click(".hdr .back"); p.wait_for_selector(".mem"); p.click(".hdr .back"); p.wait_for_selector(".cta")
    # agenda
    p.click(".tile >> text=Lịch công tác"); p.wait_for_selector(".agh")
    assert p.locator(".agh").count() == 3 and p.locator("#screen .mc").count() >= 4
    p.screenshot(path=shots / "x04_agenda.png")
    p.click("#screen .mc >> nth=0"); p.wait_for_selector(".sec")                       # opens the real detail screen
    p.screenshot(path=shots / "x05_agenda_detail.png")
    b.close()
print("JS errors:", errs or "none")
