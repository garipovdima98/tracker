# backend/security.py
from passlib.context import CryptContext
from itsdangerous import URLSafeTimedSerializer, BadSignature

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

SECRET_KEY = "dev-secret-change-me-in-prod-0123456789"
SESSION_COOKIE = "habit_rpg_session"
SESSION_MAX_AGE = 60 * 60 * 24 * 30  # 30 дней

_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="session")


def hash_password(raw: str) -> str:
    return pwd.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    try:
        return pwd.verify(raw, hashed)
    except Exception:
        return False


def make_session(user_id: int) -> str:
    return _serializer.dumps({"uid": user_id})


def read_session(token: str):
    try:
        data = _serializer.loads(token, max_age=SESSION_MAX_AGE)
        return data["uid"]
    except (BadSignature, Exception):
        return None