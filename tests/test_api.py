from conftest import login

GOOD_REC = {"country": "Việt Nam", "org": "Cơ quan X", "from": "2020-01", "to": "2021-01"}


def new_update(c):
    r = c.post("/api/updates")
    assert r.status_code == 201, r.text
    return r.json()


def test_health_and_static(client):
    assert client.get("/health").json() == {"ok": True}
    assert client.get("/").status_code == 200


def test_auth(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"username": "dangvien", "password": "x"}).status_code == 401
    login(client)
    assert client.get("/api/auth/me").json()["username"] == "dangvien"
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401


def test_schema_has_10_steps_and_dropdowns(client):
    login(client)
    steps = client.get("/api/form-schema").json()["steps"]
    assert len(steps) == 10
    basic = steps[0]["groups"]
    fields = {f["key"]: f for g in basic for f in g["f"]}
    assert len(fields["reg_province"]["options"]) == 34
    assert "Khác" in fields["reg_ward"]["optionsBy"]["default"]
    assert len(fields["ethnic"]["options"]) > 50


def test_create_copies_official_and_is_unique(client):
    login(client)
    u = new_update(client)
    assert u["status"] == "draft" and u["data"]["full_name"] == "Trần Minh Khôi"
    assert len(u["records"]["work"]) == 1 and u["changed"] == []
    r = client.post("/api/updates")
    assert r.status_code == 409 and r.json()["detail"]["id"] == u["id"]


def test_patch_reports_format_errors_but_saves(client):
    login(client)
    u = new_update(client)
    r = client.patch(f"/api/updates/{u['id']}", json={"data": {"phone": "090912345", "cccd": "123"}}).json()
    assert r["data"]["phone"] == "090912345"
    assert "phone" in r["errors"] and "cccd" in r["errors"]
    assert "Thông tin cơ bản" in r["changed"]


def test_dependent_select_clears_stale_value(client):
    login(client)
    u = new_update(client)
    r = client.patch(f"/api/updates/{u['id']}", json={"data": {"reg_province": "Thành phố Đà Nẵng"}}).json()
    assert r["data"]["reg_ward"] == ""          # "Phường Long Biên" is not an Đà Nẵng ward


def test_submit_blocked_until_valid_then_recall_and_approve(client):
    login(client, "moi")
    u = new_update(client)
    r = client.post(f"/api/updates/{u['id']}/submit")
    assert r.status_code == 422
    keys = {e["key"] for e in r.json()["detail"]["errors"]}
    assert {"full_name", "dob", "gender", "cccd", "phone", "branch", "join_date", "official_date"} <= keys
    fill = {"full_name": "Lê Văn An", "dob": "1990-01-01", "gender": "Nam", "cccd": "012345678901",
            "phone": "0912345678", "branch": "12. Chi bộ Tiểu khu 1", "join_date": "2015-03-01",
            "official_date": "2016-03-01"}
    assert client.patch(f"/api/updates/{u['id']}", json={"data": fill}).json()["errors"] == {}
    assert client.get(f"/api/updates/{u['id']}/validate").json()["valid"] is True
    s = client.post(f"/api/updates/{u['id']}/submit").json()
    assert s["status"] == "pending"
    assert client.patch(f"/api/updates/{u['id']}", json={"data": {"phone": "0900000000"}}).status_code == 409
    assert client.post(f"/api/updates/{u['id']}/recall").json()["status"] == "draft"
    client.post(f"/api/updates/{u['id']}/submit")
    a = client.post(f"/api/updates/{u['id']}/approve").json()
    assert a["status"] == "approved"
    assert client.get("/api/official").json()["data"]["full_name"] == "Lê Văn An"
    assert [e["action"] for e in a["events"]] == ["created", "submitted", "recalled", "submitted", "approved"]


def test_cross_field_rules(client):
    login(client)
    u = new_update(client)
    r = client.patch(f"/api/updates/{u['id']}", json={"data": {"join_date": "2000-01-01"}}).json()
    assert "join_date" in r["errors"]            # dob 1985 -> under 18 at joining
    r = client.patch(f"/api/updates/{u['id']}", json={"data": {"join_date": "2010-05-19",
                                                               "official_date": "2010-09-01"}}).json()
    assert "official_date" in r["errors"]        # < 12 months probation


def test_probationary_member_needs_no_official_date(client):
    login(client)
    u = new_update(client)
    r = client.patch(f"/api/updates/{u['id']}", json={"data": {"member_type": "Đảng viên dự bị",
                                                               "official_date": ""}}).json()
    assert r["errors"] == {}
    assert client.get(f"/api/updates/{u['id']}/validate").json()["valid"] is True


def test_records_crud_and_validation(client):
    login(client)
    u = new_update(client)
    base = f"/api/updates/{u['id']}/records/work"
    bad = client.post(base, json={"org": "X", "from": "2020-05", "to": "2020-01", "country": "Việt Nam"})
    assert bad.status_code == 422 and "to" in bad.json()["detail"]["errors"]
    assert client.post(base, json={"country": "Việt Nam"}).status_code == 422       # org/from required
    ok = client.post(base, json=GOOD_REC).json()
    assert len(ok["records"]["work"]) == 2
    rid = ok["records"]["work"][-1]["_id"]
    ed = client.put(f"{base}/{rid}", json={**GOOD_REC, "org": "Cơ quan Y"}).json()
    assert ed["records"]["work"][-1]["org"] == "Cơ quan Y"
    dl = client.delete(f"{base}/{rid}").json()
    assert len(dl["records"]["work"]) == 1


def test_award_form_depends_on_kind(client):
    login(client)
    u = new_update(client)
    base = f"/api/updates/{u['id']}/records/award"
    assert client.post(base, json={"kind": "Kỷ luật", "form": "Bằng khen", "year": "2020"}).status_code == 422
    assert client.post(base, json={"kind": "Kỷ luật", "form": "Khiển trách", "year": "2020"}).status_code == 201


def test_users_cannot_touch_each_others_updates(client):
    login(client)
    u = new_update(client)
    client.post("/api/auth/logout")
    login(client, "moi")
    assert client.get(f"/api/updates/{u['id']}").status_code == 404


def test_delete_draft(client):
    login(client)
    u = new_update(client)
    assert client.delete(f"/api/updates/{u['id']}").status_code == 200
    assert client.get("/api/updates").json() == []
