from uuid import UUID
import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.config import settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models import User
from app.repositories.base import Repository

bearer = HTTPBearer(auto_error=False)


def current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db=Depends(get_db),
):
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub", "type"]},
        )
        if payload["type"] != "access":
            raise ValueError()
        user = Repository(db).get(User, UUID(payload["sub"]))
        if not user or not user.is_active:
            raise ValueError()
        request.state.user_id = str(user.id)
        return user
    except (jwt.PyJWTError, ValueError, AttributeError):
        raise AppError("UNAUTHORIZED", "Необходим вход в аккаунт", 401)
