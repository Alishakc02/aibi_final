import hashlib
import hmac
import secrets
import time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from aibi.setting import Settings

router = APIRouter()


class Login(BaseModel):
    username: str
    password: str


def users() -> dict[str, dict]:
    """Configured accounts. The region limit is None for the admin."""
    found = {}
    if Settings.VIEWER_PASSWORD:
        found[Settings.VIEWER_USERNAME] = {"password": Settings.VIEWER_PASSWORD, "role": "viewer",
                                           "region": Settings.VIEWER_REGION}
    if Settings.APP_PASSWORD:
        found[Settings.APP_USERNAME] = {"password": Settings.APP_PASSWORD, "role": "admin", "region": None}
    return found


def sign(payload: str) -> str:
    return hmac.new(Settings.APP_PASSWORD.encode(), payload.encode(), hashlib.sha256).hexdigest()


def current_user(token: str) -> str | None:
    payload, _, signature = token.rpartition(".")
    expires, _, username = payload.partition(".")
    if not (expires.isdigit() and int(expires) > time.time()):
        return None
    if not secrets.compare_digest(signature.encode(), sign(payload).encode()):
        return None
    return username if username in users() else None


@router.post("/login")
def login(body: Login):
    user = users().get(body.username)
    if not (user and secrets.compare_digest(body.password.encode(), user["password"].encode())):
        raise HTTPException(401, "Wrong username or password")
    payload = f"{int(time.time()) + 8 * 3600}.{body.username}"
    return {"token": f"{payload}.{sign(payload)}", "role": user["role"]}
