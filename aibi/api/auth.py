import hashlib
import hmac
import logging
import secrets
import time
from typing import Literal, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from aibi.repo import user_repo
from aibi.setting import Settings
from aibi.util.security import DUMMY_HASH, verify_password

router = APIRouter()
audit = logging.getLogger("aibi.audit")
# without APP_SECRET a new key is made at every start, so everyone logs in again after a restart
SECRET = (Settings.APP_SECRET or secrets.token_hex(32)).encode()


class Login(BaseModel):
    username: str
    password: str
    role: Literal["admin", "viewer"]


class NewUser(BaseModel):
    username: str
    password: str
    role: Literal["admin", "viewer"]
    region: Optional[str] = None


def sign(payload: str) -> str:
    return hmac.new(SECRET, payload.encode(), hashlib.sha256).hexdigest()


def current_user(token: str) -> dict | None:
    payload, _, signature = token.rpartition(".")
    expires, _, username = payload.partition(".")
    if not (expires.isdigit() and int(expires) > time.time()):
        return None
    if not secrets.compare_digest(signature.encode(), sign(payload).encode()):
        return None
    return user_repo.get(username)  # role and region come from the database on every request


@router.post("/login")
def login(body: Login):
    user = user_repo.get(body.username)
    if not (verify_password(body.password, user["password_hash"] if user else DUMMY_HASH) and user):
        audit.info("login failed for %r", body.username[:32])
        raise HTTPException(401, "Wrong username or password")
    if user["role"] != body.role:
        audit.info("login refused: %s is not a %s", user["username"], body.role)
        raise HTTPException(403, f"This account cannot log in as {body.role}")
    payload = f"{int(time.time()) + 8 * 3600}.{user['username']}"
    return {"token": f"{payload}.{sign(payload)}", "role": user["role"], "username": user["username"]}


def require_admin(request: Request):
    if getattr(request.state, "role", None) != "admin":
        raise HTTPException(403, "Only admins can manage accounts")


@router.get("/users")
def list_users(request: Request):
    require_admin(request)
    return user_repo.list_users()


@router.post("/users", status_code=201)
def create_user(body: NewUser, request: Request):
    require_admin(request)
    user_repo.create(body.username, body.password, body.role, body.region)
    audit.info("account created: %s (%s)", body.username.strip().lower(), body.role)
    return {"created": body.username.strip().lower()}
