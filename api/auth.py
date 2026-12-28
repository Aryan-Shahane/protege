"""F1 · Sign up, sign in, sign out.

Passwords are hashed with PBKDF2-SHA256 and a per-user salt. Sessions are
random bearer tokens stored in the database.
"""
import hashlib
import hmac
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field as PField
from sqlmodel import Session, select

from db import get_session
from models import AuthToken, User

router = APIRouter(prefix="/api/auth", tags=["auth"])

_ITERATIONS = 240_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITERATIONS).hex()
    return f"pbkdf2${_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iterations, salt, digest = stored.split("$")
    except ValueError:
        return False
    check = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations)).hex()
    return hmac.compare_digest(check, digest)


def current_user(
    authorization: str = Header(default=""), session: Session = Depends(get_session)
) -> User:
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(401, "Sign in to continue.")
    row = session.get(AuthToken, token)
    user = session.get(User, row.user_id) if row else None
    if not user:
        raise HTTPException(401, "Your session has ended. Sign in again.")
    return user


def public_user(user: User) -> dict:
    return {"id": user.id, "email": user.email, "name": user.name, "plan": user.plan}


def _issue_token(session: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    session.add(AuthToken(token=token, user_id=user.id))
    session.commit()
    return token


class SignUp(BaseModel):
    name: str = PField(min_length=1, max_length=80)
    email: str = PField(min_length=3, max_length=200)
    password: str = PField(min_length=8, max_length=200)


class SignIn(BaseModel):
    email: str
    password: str


@router.post("/signup")
def signup(body: SignUp, session: Session = Depends(get_session)):
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1]:
        raise HTTPException(422, "Enter a valid email address.")
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    user = User(email=email, name=body.name.strip(), password_hash=hash_password(body.password))
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"token": _issue_token(session, user), "user": public_user(user)}


@router.post("/signin")
def signin(body: SignIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == body.email.strip().lower())).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "That email and password don't match.")
    return {"token": _issue_token(session, user), "user": public_user(user)}


@router.post("/signout")
def signout(authorization: str = Header(default=""), session: Session = Depends(get_session)):
    row = session.get(AuthToken, authorization.removeprefix("Bearer ").strip())
    if row:
        session.delete(row)
        session.commit()
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    return public_user(user)
