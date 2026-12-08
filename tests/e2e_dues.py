r"""Browser smoke test for Đảng phí. Server on :8001 with a scratch DB (see e2e_smoke.py)."""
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
    p.click(".tile >> text=Đảng phí"); p.wait_for_selector(".svcs")
    assert "135.000VNĐ" in p.locator(".duesum").inner_text(); p.screenshot(path=shots / "d01_service.png")
    # ---- pay my own dues: choose 2 of 3 months
    p.click(".svc >> text=Nộp Đảng phí"); p.wait_for_selector(".fee")
    assert p.locator(".fee.on").count() == 3 and "135.000VNĐ" in p.locator("#dtot").inner_text()
    p.screenshot(path=shots / "d02_pay.png")
    p.click(".fee.on >> nth=-1"); assert p.locator(".fee.on").count() == 2 and "90.000VNĐ" in p.locator("#dtot").inner_text()
    p.click(".fee.on >> nth=-1"); p.click(".fee.on >> nth=-1")                      # untick everything -> button disabled
    assert p.locator("#dpay").is_disabled() and "0VNĐ" in p.locator("#dtot").inner_text()
    p.click(".fee:not(.on):not(.paid) >> nth=0"); p.click(".fee:not(.on):not(.paid) >> nth=0")
    assert "90.000VNĐ" in p.locator("#dtot").inner_text()
    p.click("#dpay"); p.wait_for_selector(".qrbox img")
    p.wait_for_function("document.querySelector('.qrbox img').naturalWidth>0")        # real QR image loaded
    cd = p.locator("#dcd").inner_text(); assert cd.startswith("14:") or cd.startswith("15:"), cd
    assert "DP" in p.locator(".payinfo").inner_text() and p.locator("a.dl[download]").count() == 1
    p.screenshot(path=shots / "d03_qr.png")
    p.click("[data-act=duesBank]"); p.wait_for_selector(".okc"); p.screenshot(path=shots / "d04_success.png")
    p.click("[data-act=duesFinish]"); p.wait_for_selector(".svcs")
    assert "45.000VNĐ" in p.locator(".duesum").inner_text()
    # ---- pay on behalf of the secretary; the bank confirmation arrives while the QR screen is open (polling)
    p.click(".svc >> text=Nộp hộ"); p.wait_for_selector(".mem"); p.screenshot(path=shots / "d05_who.png")
    p.fill("#dwq", "nguyen the"); p.wait_for_function("document.querySelectorAll('.mem').length==1"); p.click(".mem")
    p.wait_for_selector(".fee"); assert "Nguyễn Thế Vinh" in p.locator(".body").inner_text() and "60.000VNĐ" in p.locator("#dtot").inner_text()
    p.click("#dpay"); p.wait_for_selector(".qrbox img")
    assert "Nộp hộ cho: Nguyễn Thế Vinh" in p.locator(".payinfo").inner_text()
    iid = p.evaluate("document.querySelector('.qrbox img').src.match(/invoices\/(\d+)/)[1]")
    p.evaluate("id => fetch('/api/dues/invoices/'+id+'/confirm',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})", iid)
    p.wait_for_selector(".okc", timeout=8000)                                           # screen switched by itself
    p.click("[data-act=duesFinish]"); p.wait_for_selector(".svcs")
    # ---- back navigation: pay screen -> who -> dues -> home
    p.click(".svc >> text=Nộp hộ"); p.click(".mem >> nth=0"); p.wait_for_selector(".fee")
    p.click(".hdr .back"); p.wait_for_selector("#dwq"); p.click(".hdr .back"); p.wait_for_selector(".svcs"); p.click(".hdr .back"); p.wait_for_selector(".cta")
    b.close()
print("JS errors:", errs or "none")
