import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp()) / "test.db"
os.environ["APP_DB_URL"] = f"sqlite:///{_tmp.as_posix()}"
os.environ["GOVBOT_GATEWAY_URL"] = ""   # a developer app/.env must not switch tests to gateway mode
os.environ["GOVBOT_SECRET_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from backend import db, seed
from backend.main import app


@pytest.fixture()
def client():
    db.reset_db()
    seed.run()
    with TestClient(app) as c:
        yield c


def login(c, user="dangvien"):
    r = c.post("/api/auth/login", json={"username": user, "password": "123456"})
    assert r.status_code == 200, r.text
    return c
