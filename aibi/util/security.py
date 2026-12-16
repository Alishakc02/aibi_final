"""Password hashing with scrypt (standard library). Only the hash is ever stored."""
import hashlib
import hmac
import os

N, R, P = 2**14, 8, 1


def hash_password(password: str) -> str:
    salt = os.urandom(16)  # a different random salt for every password
    digest = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P)
    return f"scrypt${N}${R}${P}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        attempt = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p))
        return hmac.compare_digest(attempt, bytes.fromhex(digest))
    except (ValueError, TypeError):
        return False


# checked when the username does not exist, so a wrong username takes as long as a wrong password
DUMMY_HASH = hash_password("not-a-real-password")
