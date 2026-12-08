from conftest import login


def titles(c, **params):
    return [r["title"] for r in c.get("/api/resolutions", params=params).json()]


def test_list_status_and_done_flags(client):
    login(client)
    rs = client.get("/api/resolutions").json()
    assert {r["status"] for r in rs} == {"planned", "ongoing", "ended"}
    mine = {r["title"]: r for r in rs}
    assert mine["HTNQ mới"]["done"] is True and mine["HTNQ cấp cơ sở"]["done"] is False
    assert mine["HTNQ mới"]["docs"][0]["kind"] == "pdf"


def test_search_ignores_case_and_accents(client):
    login(client)
    expected = {"Nghị quyết 18-NQ/TW về tiếp tục đổi mới, phát triển và nâng cao hiệu quả kinh tế tập thể"}
    assert set(titles(client, q="NGHI QUYET 18")) == expected
    assert set(titles(client, q="nghị quyết 18")) == expected
    assert titles(client, q="khong co ket qua") == []
    assert "HTNQ mới" in titles(client, q="htnq MOI")


def test_filters(client):
    login(client)
    assert all(r["status"] == "ended" for r in client.get("/api/resolutions", params={"status": "ended"}).json())
    assert titles(client, done="done") and all(
        r["done"] for r in client.get("/api/resolutions", params={"done": "done"}).json())
    assert all(not r["done"] for r in client.get("/api/resolutions", params={"done": "todo"}).json())
    both = client.get("/api/resolutions", params={"status": "ongoing", "done": "todo"}).json()
    assert both and all(r["status"] == "ongoing" and not r["done"] for r in both)
    today = client.get("/api/resolutions").json()
    ongoing = next(r for r in today if r["status"] == "ongoing")
    assert ongoing["title"] in titles(client, day=ongoing["start_at"][:10])
    assert client.get("/api/resolutions", params={"status": "x"}).status_code == 422
    assert client.get("/api/resolutions", params={"day": "31/12/2026"}).status_code == 422


def test_complete_only_when_ongoing_and_idempotent(client):
    login(client)
    rs = {r["status"]: r for r in client.get("/api/resolutions").json() if not r["done"]}
    assert client.post(f"/api/resolutions/{rs['planned']['id']}/complete").status_code == 409
    assert client.post(f"/api/resolutions/{rs['ended']['id']}/complete").status_code == 409
    ok = client.post(f"/api/resolutions/{rs['ongoing']['id']}/complete").json()
    assert ok["done"] is True and ok["done_at"]
    assert client.post(f"/api/resolutions/{rs['ongoing']['id']}/complete").json()["done"] is True
    login(client, "moi")                                  # completion is per user
    assert client.get(f"/api/resolutions/{rs['ongoing']['id']}").json()["done"] is False
    assert client.get("/api/resolutions/999").status_code == 404
