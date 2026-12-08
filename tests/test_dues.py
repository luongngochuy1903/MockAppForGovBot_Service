from datetime import datetime, timedelta

from sqlmodel import Session

from backend import db
from backend.models import Invoice
from conftest import login


def dues(c, member=None):
    return c.get("/api/dues", params={"member_id": member} if member else {}).json()


def unpaid_ids(d):
    return [i["id"] for i in d["items"] if i["status"] == "unpaid"]


def test_requires_login(client):
    assert client.get("/api/dues").status_code == 401


def test_list_shows_paid_and_unpaid(client):
    login(client)
    d = dues(client)
    assert d["member"]["name"] == "Trần Minh Khôi" and d["member"]["card_no"] == "12345"
    assert len(d["items"]) == 6 and len(unpaid_ids(d)) == 3 and d["total_unpaid"] == 3 * 45000
    assert d["items"][-1]["label"].startswith("Đảng phí tháng ")
    login(client, "dv03")
    assert dues(client)["total_unpaid"] == 0                              # "Đảng viên không có khoản nộp nào"


def test_pay_selected_months_end_to_end(client):
    login(client)
    ids = unpaid_ids(dues(client))
    r = client.post("/api/dues/invoices", json={"fee_ids": ids[:2]})
    assert r.status_code == 201
    inv = r.json()
    assert inv["amount"] == 90000 and inv["status"] == "pending" and inv["code"].startswith("#DP")
    assert 0 < inv["seconds_left"] <= 900 and len(inv["months"]) == 2
    qr = client.get(f"/api/dues/invoices/{inv['id']}/qr.svg")
    assert qr.status_code == 200 and qr.headers["content-type"].startswith("image/svg+xml") and "<svg" in qr.text
    assert dues(client)["total_unpaid"] == 135000                          # nothing paid until the bank confirms
    paid = client.post(f"/api/dues/invoices/{inv['id']}/confirm").json()
    assert paid["status"] == "paid" and paid["paid_at"]
    assert dues(client)["total_unpaid"] == 45000
    assert client.post(f"/api/dues/invoices/{inv['id']}/confirm").status_code == 409     # no double payment
    assert client.post("/api/dues/invoices", json={"fee_ids": ids[:1]}).status_code == 422  # already paid


def test_validation(client):
    login(client)
    assert client.post("/api/dues/invoices", json={"fee_ids": []}).status_code == 422
    assert client.post("/api/dues/invoices", json={"fee_ids": [99999]}).status_code == 422
    other = unpaid_ids(dues(client, 2))                                     # a colleague's fee, paid as if it were mine
    assert client.post("/api/dues/invoices", json={"fee_ids": other}).status_code == 422


def test_pay_on_behalf_of_a_colleague(client):
    login(client)
    bithu = next(m["id"] for m in client.get("/api/members").json() if m["position"] == "Bí thư chi bộ")
    ids = unpaid_ids(dues(client, bithu))
    assert len(ids) == 1
    inv = client.post("/api/dues/invoices", json={"member_id": bithu, "fee_ids": ids}).json()
    assert inv["payee"]["name"] == "Nguyễn Thế Vinh" and inv["amount"] == 60000
    client.post(f"/api/dues/invoices/{inv['id']}/confirm")
    assert dues(client, bithu)["total_unpaid"] == 0 and dues(client)["total_unpaid"] == 135000   # my own dues untouched
    login(client, "bithu")
    assert client.get(f"/api/dues/invoices/{inv['id']}").status_code == 404                 # only the payer sees the invoice


def test_expired_and_cancelled_invoices_cannot_be_paid(client):
    login(client)
    ids = unpaid_ids(dues(client))
    inv = client.post("/api/dues/invoices", json={"fee_ids": ids[:1]}).json()
    with Session(db.get_engine()) as s:
        row = s.get(Invoice, inv["id"])
        row.expires_at = datetime.now() - timedelta(minutes=1)
        s.add(row); s.commit()
    assert client.get(f"/api/dues/invoices/{inv['id']}").json()["status"] == "expired"
    assert client.post(f"/api/dues/invoices/{inv['id']}/confirm").status_code == 409
    again = client.post("/api/dues/invoices", json={"fee_ids": ids[:1]}).json()           # "Tạo lại"
    assert client.post(f"/api/dues/invoices/{again['id']}/cancel").json()["status"] == "cancelled"
    assert client.post(f"/api/dues/invoices/{again['id']}/confirm").status_code == 409
    assert dues(client)["total_unpaid"] == 135000


def test_new_qr_replaces_older_pending_invoice(client):
    login(client)
    ids = unpaid_ids(dues(client))
    a = client.post("/api/dues/invoices", json={"fee_ids": ids[:1]}).json()
    b = client.post("/api/dues/invoices", json={"fee_ids": ids[:2]}).json()
    assert client.get(f"/api/dues/invoices/{a['id']}").json()["status"] == "cancelled"
    assert client.get(f"/api/dues/invoices/{b['id']}").json()["status"] == "pending"
