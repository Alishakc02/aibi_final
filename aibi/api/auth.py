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


def sign(expires: str) -> str:
    return hmac.new(Settings.APP_PASSWORD.encode(), expires.encode(), hashlib.sha256).hexdigest()


def valid(token: str) -> bool:
    expires, _, signature = token.partition(".")
    if not (expires.isdigit() and int(expires) > time.time()):
        return False
    return secrets.compare_digest(signature.encode(), sign(expires).encode())


@router.post("/login")
def login(body: Login):
    ok = (Settings.APP_PASSWORD
          and secrets.compare_digest(body.username.encode(), Settings.APP_USERNAME.encode())
          and secrets.compare_digest(body.password.encode(), Settings.APP_PASSWORD.encode()))
    if not ok:
        raise HTTPException(401, "Wrong username or password")
    expires = str(int(time.time()) + 8 * 3600)
    return {"token": f"{expires}.{sign(expires)}"}
