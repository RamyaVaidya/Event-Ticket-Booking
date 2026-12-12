"""Registration, login and JWT-based access control."""
import hashlib, hmac, os, secrets, sqlite3
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from pydantic import BaseModel, EmailStr, Field

from .db import connect

SECRET = os.getenv("SECRET_KEY") or secrets.token_hex(32)
router = APIRouter(prefix="/api/auth")
bearer = HTTPBearer()


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


def hash_password(password: str, salt: bytes) -> str:
    return salt.hex() + ":" + hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


@router.post("/register", status_code=201)
def register(body: Credentials):
    email = body.email.lower()
    is_admin = email == os.getenv("ADMIN_EMAIL", "").lower()
    try:
        with connect() as db:
            db.execute("INSERT INTO users(email,password,is_admin) VALUES(?,?,?)",
                       (email, hash_password(body.password, os.urandom(16)), is_admin))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Email is already registered")
    return {"email": email}


@router.post("/login")
def login(body: Credentials):
    with connect() as db:
        user = db.execute("SELECT * FROM users WHERE email=?", (body.email.lower(),)).fetchone()
    salt = bytes.fromhex(user["password"].split(":")[0]) if user else b""
    if not user or not hmac.compare_digest(user["password"], hash_password(body.password, salt)):
        raise HTTPException(401, "Wrong email or password")
    claims = {"sub": str(user["id"]), "admin": bool(user["is_admin"]),
              "exp": datetime.now(timezone.utc) + timedelta(hours=8)}
    return {"token": jwt.encode(claims, SECRET, "HS256"), "is_admin": claims["admin"]}


def current_user(cred=Depends(bearer)) -> dict:
    try:
        return jwt.decode(cred.credentials, SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Invalid or expired token")


def admin_user(user=Depends(current_user)) -> dict:
    if not user["admin"]:
        raise HTTPException(403, "Admin only")
    return user
