from datetime import timedelta, timezone
from sqlalchemy import update
from app.core.errors import AppError
from app.core.security import (
    hash_password,
    verify_password,
    access_token,
    refresh_token,
    token_hash,
)
from app.models import User, RefreshSession, now
from app.repositories.base import Repository


class AuthService:
    def __init__(self, db):
        self.db, self.repo = db, Repository(db)

    def register(self, data):
        email = str(data.email).lower()
        if self.repo.one(User, User.email == email):
            raise AppError("EMAIL_EXISTS", "Этот email уже зарегистрирован", 409)
        user = self.repo.add(
            User, email=email, full_name=data.full_name, password_hash=hash_password(data.password)
        )
        return self.issue(user)

    def login(self, data):
        user = self.repo.one(User, User.email == str(data.email).lower())
        if not user or not verify_password(data.password, user.password_hash) or not user.is_active:
            raise AppError("INVALID_CREDENTIALS", "Неверный email или пароль", 401)
        return self.issue(user)

    def issue(self, user):
        token = refresh_token()
        self.repo.add(
            RefreshSession,
            user_id=user.id,
            token_hash=token_hash(token),
            expires_at=now() + timedelta(days=30),
        )
        self.db.commit()
        return {"access_token": access_token(user.id), "token_type": "bearer"}, token

    def refresh(self, token):
        session = self.repo.one(
            RefreshSession, RefreshSession.token_hash == token_hash(token or "")
        )
        if not session or session.expires_at.replace(tzinfo=timezone.utc) <= now():
            raise AppError("SESSION_EXPIRED", "Войдите в аккаунт снова", 401)
        claimed = self.db.execute(
            update(RefreshSession)
            .where(RefreshSession.id == session.id, RefreshSession.revoked.is_(False))
            .values(revoked=True)
        )
        if claimed.rowcount != 1:
            raise AppError("SESSION_EXPIRED", "Сессия уже завершена", 401)
        user = self.repo.get(User, session.user_id)
        if not user or not user.is_active:
            raise AppError("SESSION_EXPIRED", "Сессия завершена", 401)
        return self.issue(user)

    def logout(self, token):
        session = self.repo.one(
            RefreshSession, RefreshSession.token_hash == token_hash(token or "")
        )
        if session:
            session.revoked = True
            self.db.commit()
