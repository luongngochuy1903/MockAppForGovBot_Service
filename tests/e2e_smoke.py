r"""Browser smoke test (Playwright + system Edge). Run: .venv\Scripts\python tests\e2e_smoke.py [shots_dir]
Needs the server on http://127.0.0.1:8001 started with a scratch DB, e.g.
  set APP_DB_URL=sqlite:///data/e2e.db & .venv\Scripts\python -m uvicorn backend.main:app --port 8001
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8001"
shots = Path(sys.argv[1] if len(sys.argv) > 1 else "shots"); shots.mkdir(exist_ok=True, parents=True)


def txt(p, sel):
    return p.locator(sel).inner_text()


with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True)
    p = b.new_page(viewport={"width": 700, "height": 900})
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.on("console", lambda m: m.type == "error" and errs.append(m.text))
    p.goto(BASE)
    p.wait_for_selector(".login")
    p.screenshot(path=shots / "01_login.png")
    p.fill("#lg_u", "moi"); p.click("[data-act=login]")
    p.wait_for_selector(".cta"); p.screenshot(path=shots / "02_home.png")
    p.click(".cta"); p.wait_for_selector(".fab"); p.screenshot(path=shots / "03_list_empty.png")
    p.click(".fab"); p.wait_for_selector("#fbody"); p.screenshot(path=shots / "04_step1.png")
    # dependent dropdown: province -> ward
    p.select_option("#df_reg_province", "Thành phố Đà Nẵng")
    assert "Phường Hải Châu" in p.locator("#df_reg_ward").inner_text()
    # format error shows inline after blur
    p.fill("#df_phone", "090912345"); p.fill("#df_cccd", "123"); p.click("#df_full_name")
    p.wait_for_function("document.querySelector('[data-for=phone]').textContent.length>0")
    # jump to last step and try to submit -> blocked
    p.click(".stp:nth-child(10)"); p.wait_for_selector("[data-act=send]")
    p.click("[data-act=send]"); p.wait_for_selector(".has-err")
    p.screenshot(path=shots / "05_submit_blocked.png")
    assert txt(p, ".stp.on b") == "1"
    # fill step 1
    vals = {"full_name": "Lê Văn An", "dob": "1990-01-01", "cccd": "012345678901", "phone": "0912345678",
            "join_date": "2015-03-01", "official_date": "2016-03-01"}
    for k, v in vals.items():
        p.fill(f"#df_{k}", v)
    p.select_option("#df_gender", "Nam"); p.select_option("#df_branch", "12. Chi bộ Tiểu khu 1")
    p.select_option("#df_reg_province", "Thành phố Hà Nội"); p.select_option("#df_reg_ward", "Phường Long Biên")
    p.click("#df_full_name")
    # a list step: add a record with a validation error, then fix it
    p.click(".stp:nth-child(2)"); p.wait_for_selector("[data-act=add]"); p.click("[data-act=add]")
    p.fill("#sf_org", "Cơ quan X"); p.fill("#sf_from", "2020-05"); p.fill("#sf_to", "2020-01")
    p.select_option("#sf_country", "Việt Nam"); p.click("[data-act=sheetsave]")
    p.wait_for_selector(".sh .has-err"); p.screenshot(path=shots / "06_sheet_error.png")
    p.fill("#sf_to", "2021-01"); p.click("[data-act=sheetsave]"); p.wait_for_selector(".rc")
    # submit
    p.click(".stp:nth-child(10)"); p.click("[data-act=send]"); p.wait_for_selector("[data-act=dlgsend]")
    p.screenshot(path=shots / "07_confirm.png"); p.click("[data-act=dlgsend]")
    p.wait_for_selector("[data-act=recall]"); assert "Chờ phê duyệt" in txt(p, ".hdr")
    p.screenshot(path=shots / "08_pending.png")
    p.click(".tabs button:nth-child(2)"); p.wait_for_selector(".demo"); p.screenshot(path=shots / "09_process.png")
    p.click("[data-act=approve]"); p.wait_for_function("document.querySelector('.hdr').innerText.includes('Đã phê duyệt')")
    p.screenshot(path=shots / "10_approved.png")
    p.click(".hdr .back"); p.wait_for_selector(".lrow"); p.screenshot(path=shots / "11_list.png")
    # persistence across reload
    p.reload(); p.wait_for_selector(".cta"); p.click(".tile[data-t=info]"); p.click("[data-act=official]")
    p.wait_for_selector(".sec"); assert "Lê Văn An" in txt(p, ".body"); p.screenshot(path=shots / "12_official.png")
    # mobile viewport = full screen
    m = b.new_context(viewport={"width": 390, "height": 800}, storage_state=p.context.storage_state()).new_page(); m.goto(BASE); m.wait_for_selector(".cta")
    m.screenshot(path=shots / "13_mobile.png")
    b.close()
print("JS errors:", errs or "none")
