r"""Browser smoke test for Sinh hoạt chi bộ. Server on :8001 with a scratch DB (see e2e_smoke.py)."""
import sys
from datetime import date, timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8001"
shots = Path(sys.argv[1] if len(sys.argv) > 1 else "shots"); shots.mkdir(exist_ok=True, parents=True)
tmr = (date.today() + timedelta(days=1)).isoformat()


def login(p, user):
    p.goto(BASE); p.wait_for_selector("#lg_u"); p.fill("#lg_u", user); p.click("[data-act=login]"); p.wait_for_selector(".cta")


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True)
    ctx = b.new_context(viewport={"width": 700, "height": 900}); p = ctx.new_page()
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    # ---------------- member
    login(p, "dangvien")
    p.screenshot(path=shots / "m01_home.png")
    p.click(".tile[data-act=openMeetings]"); p.wait_for_selector(".mc"); p.screenshot(path=shots / "m02_list.png")
    assert p.locator(".tabs button.on").inner_text() == "Thường kỳ"
    p.fill("#mq", "không có kết quả này"); assert p.locator(".mc").count() == 0
    p.fill("#mq", "tháng"); assert p.locator(".mc").count() >= 1
    p.fill("#mq", "")
    p.click(".mc [data-act=absent] >> nth=0"); p.wait_for_selector(".sh")
    p.click("[data-act=msheetsave]"); p.wait_for_selector(".sh .has-err")           # reason required
    p.fill("#sf_reason", "Đi công tác xa"); p.screenshot(path=shots / "m03_absent.png"); p.click("[data-act=msheetsave]")
    p.wait_for_selector("text=Đã báo vắng"); p.screenshot(path=shots / "m04_absent_done.png")
    p.click(".tabs button:has-text('Chuyên đề')"); p.wait_for_selector("text=Đang diễn ra")
    p.click("[data-act=checkin]"); p.wait_for_selector("text=Đã điểm danh"); p.screenshot(path=shots / "m05_checkin.png")
    p.click(".mc-h >> nth=0"); p.wait_for_selector(".doc"); p.screenshot(path=shots / "m06_detail.png")
    p.click(".hdr .back"); p.click(".hdr .back"); p.wait_for_selector(".cta")
    p.click(".tabbar [data-act=profile]"); p.click("[data-act=logout]"); p.wait_for_selector("#lg_u")
    # ---------------- secretary
    login(p, "bithu")
    p.click(".tile[data-act=openMeetings]"); p.wait_for_selector(".fab"); p.click(".fab"); p.wait_for_selector(".sh")
    p.fill("#sf_title", "Sinh hoạt chi bộ demo"); p.fill("#sf_date", tmr); p.fill("#sf_start", "08:30"); p.fill("#sf_end", "10:00")
    p.fill("#sf_place", "Hội trường"); p.select_option("#sf_kind", "Thường kỳ")
    p.check("input[name=sf_docs] >> nth=0"); p.screenshot(path=shots / "m07_create.png")
    p.click("[data-act=msheetsave]"); p.wait_for_selector("text=Khung giờ bị quá tải") if False else p.wait_for_timeout(600)
    p.screenshot(path=shots / "m08_create_result.png")
    clash = p.locator(".sh .emsg").all_inner_texts()
    print("create result errors:", [c for c in clash if c])
    if any("quá tải" in c for c in clash):               # seeded meeting sits on the same slot -> move it
        p.fill("#sf_start", "16:00"); p.fill("#sf_end", "17:30"); p.click("[data-act=msheetsave]")
    p.wait_for_selector(".mc:has-text('Sinh hoạt chi bộ demo')")
    p.click(".mc:has-text('Sinh hoạt chi bộ demo') .mc-h"); p.wait_for_selector("[data-act=mstart]")
    p.screenshot(path=shots / "m09_sec_detail.png")
    p.click("[data-act=mstart]"); p.wait_for_selector("[data-act=mend]")
    p.click("[data-act=checkin]"); p.wait_for_selector("text=Đã điểm danh")
    p.click("[data-act=mend]"); p.wait_for_selector(".sh"); p.fill("#sf_conclusion", "Chi bộ thống nhất toàn bộ nội dung."); p.click("[data-act=msheetsave]")
    p.wait_for_selector("[data-act=mreport]"); p.click("[data-act=mreport]"); p.wait_for_selector(".sh")
    for k, v in (("prep", "5"), ("attend", "4"), ("content", "4")): p.select_option(f"#sf_{k}", v)
    p.screenshot(path=shots / "m10_report.png"); p.click("[data-act=msheetsave]")
    p.wait_for_selector("text=Báo cáo kết quả"); p.screenshot(path=shots / "m11_report_done.png")
    b.close()
print("JS errors:", errs or "none")
