"""GovBot integration on the host BACKEND: hands the browser a short-lived token for the signed-in user.

The secret key (GOVBOT_SECRET_KEY) stays here. The browser only ever receives the token, and only while logged in.
With no GOVBOT_GATEWAY_URL / GOVBOT_SECRET_KEY set, the status endpoint says "disabled" and the widget uses its built-in mock.
"""
import os

from fastapi import APIRouter, Depends, HTTPException

from govbot.host import GovBotError, fetch_token

from .models import User
from .security import current_user

router = APIRouter(prefix="/api/govbot")


def _cfg() -> tuple[str, str]:
    return os.environ.get("GOVBOT_GATEWAY_URL", "").strip(), os.environ.get("GOVBOT_SECRET_KEY", "").strip()


@router.get("/status")
def status():
    url, key = _cfg()
    return {"enabled": bool(url and key), "gatewayUrl": url if (url and key) else None}


@router.get("/token")
def token(user: User = Depends(current_user)):
    url, key = _cfg()
    if not (url and key):
        raise HTTPException(404, "GovBot gateway is not configured")
    try:
        out = fetch_token(url, key, str(user.id))
    except GovBotError:
        raise HTTPException(502, "Không kết nối được GovBot")
    return {"token": out["token"], "expiresIn": out["expiresIn"]}
