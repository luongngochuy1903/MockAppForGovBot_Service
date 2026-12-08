from datetime import date, timedelta

from conftest import login

TOMORROW = (date.today() + timedelta(days=1)).isoformat()
NEW = {"kind": "Thường kỳ", "title": "Sinh hoạt chi bộ thử nghiệm", "date": TOMORROW, "start": "13:00",
       "end": "15:00", "place": "Hội trường", "docs": ["Chương trình hành động số 12"]}


def by_title(c, text):
    return next(m for m in c.get("/api/meetings").json() if text in m["title"])


def test_seed_and_listing(client):
    login(client)
    ms = client.get("/api/meetings").json()
    assert {m["status"] for m in ms} == {"planned", "ongoing", "ended"}
    assert {m["kind"] for m in ms} == {"Cấp ủy", "Thường kỳ", "Chuyên đề"}
    assert client.get("/api/auth/me").json()["role"] == "member"
    assert "roster" not in client.get(f"/api/meetings/{ms[0]['id']}").json()


def test_member_cannot_manage(client):
    login(client)
    assert client.post("/api/meetings", json=NEW).status_code == 403
    m = by_title(client, "tháng")
    assert client.post(f"/api/meetings/{m['id']}/start").status_code == 403


def test_absent_checkin_cancel(client):
    login(client)
    planned = next(m for m in client.get("/api/meetings").json() if m["status"] == "planned")
    ongoing = next(m for m in client.get("/api/meetings").json() if m["status"] == "ongoing")
    assert client.post(f"/api/meetings/{planned['id']}/absent", json={"reason": ""}).status_code == 422
    r = client.post(f"/api/meetings/{planned['id']}/absent", json={"reason": "Đi công tác xa"}).json()
    assert r["my"] == {"status": "absent", "reason": "Đi công tác xa"} and r["counts"]["absent"] == 1
    assert client.post(f"/api/meetings/{planned['id']}/checkin").status_code == 409     # not ongoing yet
    assert client.delete(f"/api/meetings/{planned['id']}/attendance").json()["my"] is None
    assert client.delete(f"/api/meetings/{planned['id']}/attendance").status_code == 409
    r = client.post(f"/api/meetings/{ongoing['id']}/checkin").json()
    assert r["my"]["status"] == "present"


def test_secretary_full_lifecycle(client):
    login(client, "bithu")
    bad = client.post("/api/meetings", json={**NEW, "title": "x", "end": "12:00", "date": "2020-01-01"})
    errs = bad.json()["detail"]["errors"]
    assert bad.status_code == 422 and {"title", "end", "date"} <= set(errs)
    m = client.post("/api/meetings", json=NEW)
    assert m.status_code == 201, m.text
    m = m.json()
    assert m["status"] == "planned" and len(m["roster"]) == 6
    # overlapping time slot on the same day is refused ("Khung giờ bị quá tải")
    clash = client.post("/api/meetings", json={**NEW, "title": "Cuộc họp trùng giờ", "start": "14:00", "end": "16:00"})
    assert clash.status_code == 422 and "quá tải" in clash.json()["detail"]["errors"]["start"]
    assert client.post(f"/api/meetings/{m['id']}/end", json={"conclusion": "x" * 20}).status_code == 409
    assert client.post(f"/api/meetings/{m['id']}/start").json()["status"] == "ongoing"
    client.post(f"/api/meetings/{m['id']}/checkin")
    assert client.post(f"/api/meetings/{m['id']}/end", json={"conclusion": "ngắn"}).status_code == 422
    e = client.post(f"/api/meetings/{m['id']}/end", json={"conclusion": "Chi bộ thống nhất toàn bộ nội dung."}).json()
    assert e["status"] == "ended" and e["conclusion"]
    assert client.post(f"/api/meetings/{m['id']}/checkin").status_code == 409            # ended
    assert client.post(f"/api/meetings/{m['id']}/report", json={"prep": "9"}).status_code == 422
    r = client.post(f"/api/meetings/{m['id']}/report", json={"prep": "5", "attend": "4", "content": "3"}).json()
    assert r["report"]["avg"] == 4.0 and r["report"]["present"] == 1 and r["report"]["total"] == 6
    assert client.post(f"/api/meetings/{m['id']}/report", json={"prep": "5", "attend": "4", "content": "3"}).status_code == 409


def test_delete_only_planned(client):
    login(client, "bithu")
    m = client.post("/api/meetings", json=NEW).json()
    assert client.delete(f"/api/meetings/{m['id']}").status_code == 200
    ongoing = next(x for x in client.get("/api/meetings").json() if x["status"] == "ongoing")
    assert client.delete(f"/api/meetings/{ongoing['id']}").status_code == 409


def test_schema_lists_people_and_docs(client):
    login(client, "bithu")
    sch = client.get("/api/meetings/schema").json()
    f = {x["key"]: x for x in sch["meeting"]}
    assert "Nguyễn Thế Vinh" in f["preparer"]["options"] and len(f["docs"]["options"]) == 8
