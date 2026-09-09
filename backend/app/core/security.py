import hashlib
import json
import secrets
from datetime import timedelta
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from cryptography.fernet import Fernet
from app.core.config import settings
from app.models import now

hasher = PasswordHasher()


def hash_password(value):
    return hasher.hash(value)


def verify_password(value, hashed):
    try:
        return hasher.verify(hashed, value)
    except VerificationError:
        return False


def access_token(user_id):
    return jwt.encode(
        {"sub": str(user_id), "type": "access", "iat": now(), "exp": now() + timedelta(minutes=15)},
        settings.jwt_secret,
        algorithm="HS256",
    )


def refresh_token():
    return secrets.token_urlsafe(48)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def encrypt(credentials):
    return {
        "ciphertext": Fernet(settings.encryption_key.encode())
        .encrypt(json.dumps(credentials).encode())
        .decode()
    }


def decrypt(value):
    return json.loads(
        Fernet(settings.encryption_key.encode()).decrypt(value["ciphertext"].encode())
    )
