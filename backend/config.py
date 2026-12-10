import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
try:                                              # optional: APP_* and GOVBOT_* settings can live in app/.env (real env vars win)
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
except ImportError:
    pass
WEB_DIR = ROOT / "web"
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

DB_URL = os.environ.get("APP_DB_URL", f"sqlite:///{(DATA_DIR / 'app.db').as_posix()}")
SECRET_KEY = os.environ.get("APP_SECRET_KEY", "dev-only-change-me")
COOKIE_NAME = "sid"
COOKIE_MAX_AGE = 60 * 60 * 12
