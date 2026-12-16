import re
from functools import lru_cache

from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from aibi.model.user import Base, User
from aibi.setting import Settings
from aibi.util.security import hash_password

ROLES = ("admin", "viewer")


@lru_cache
def engine_for(url: str):
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    return engine


def engine():
    return engine_for(Settings.USERS_DB_URL)


def get(username: str) -> dict | None:
    with Session(engine()) as session:
        user = session.scalar(select(User).where(User.username == username.strip().lower()))
        if not user:
            return None
        return {"username": user.username, "role": user.role, "region": user.region,
                "password_hash": user.password_hash}


def list_users() -> list[dict]:
    with Session(engine()) as session:
        return [{"username": u.username, "role": u.role, "region": u.region,
                 "created_at": u.created_at.isoformat(timespec="seconds")}
                for u in session.scalars(select(User).order_by(User.id))]


def create(username: str, password: str, role: str, region: str | None = None) -> None:
    username = username.strip().lower()
    region = (region or "").strip() or None
    if not re.fullmatch(r"[a-z0-9_.-]{3,32}", username):
        raise ValueError("Username must be 3 to 32 letters, digits, dots, dashes or underscores")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    if role not in ROLES:
        raise ValueError("Role must be admin or viewer")
    if role == "viewer" and not region:
        raise ValueError("A viewer needs a region")
    try:
        with Session(engine()) as session:
            session.add(User(username=username, password_hash=hash_password(password),
                             role=role, region=region if role == "viewer" else None))
            session.commit()
    except IntegrityError:
        raise ValueError("That username already exists")
