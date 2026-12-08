from conftest import login


def test_requires_login(client):
    assert client.get("/api/members").status_code == 401
    assert client.get("/api/agenda").status_code == 401


def test_member_directory_and_search(client):
    login(client)
    ms = client.get("/api/members").json()
    assert len(ms) == 6 and ms[0]["position"] == "Bí thư chi bộ"          # secretary listed first
    assert [m["name"] for m in client.get("/api/members", params={"q": "PHAM thi lan"}).json()] == ["Phạm Thị Lan"]
    assert client.get("/api/members", params={"q": "zzz"}).json() == []


def test_member_detail_hides_sensitive_fields(client):
    login(client)
    uid = next(m["id"] for m in client.get("/api/members").json() if m["name"] == "Trần Minh Khôi")
    d = client.get(f"/api/members/{uid}").json()
    assert d["profile"]["full_name"] == "Trần Minh Khôi" and d["profile"]["join_date"] == "2010-05-19"
    assert "cccd" not in d["profile"] and "reg_detail" not in d["profile"]
    assert client.get("/api/members/999").status_code == 404


def test_agenda_mixes_meetings_and_resolutions_in_time_order(client):
    login(client)
    items = client.get("/api/agenda").json()
    assert {i["type"] for i in items} == {"meeting", "resolution"}
    assert [i["start_at"] for i in items] == sorted(i["start_at"] for i in items)
    assert not any(i["status"] == "ended" and i["end_at"] < "2000" for i in items)
    titles = " ".join(i["title"] for i in items)
    assert "cách đây hai tháng" not in titles                              # ended > 14 days ago is dropped
