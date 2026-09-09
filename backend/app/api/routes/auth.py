from fastapi import APIRouter, Depends, Response, Request
from app.core.database import get_db
from app.core.config import settings
from app.core.errors import AppError
from app.api.deps import current_user
from app.schemas.auth import Register, Login
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


def session_response(result, response):
    body, refresh = result
    response.set_cookie(
        "refresh_token",
        refresh,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=2592000,
        path="/api/v1/auth",
    )
    return body


def check_origin(request):
    origin = request.headers.get("origin")
    if origin and origin != settings.frontend_url:
        raise AppError("INVALID_ORIGIN", "Недопустимый источник запроса", 403)


@router.post("/register", status_code=201)
def register(data: Register, response: Response, db=Depends(get_db)):
    return session_response(AuthService(db).register(data), response)


@router.post("/login")
def login(data: Login, response: Response, db=Depends(get_db)):
    return session_response(AuthService(db).login(data), response)


@router.post("/refresh")
def refresh(request: Request, response: Response, db=Depends(get_db)):
    check_origin(request)
    return session_response(AuthService(db).refresh(request.cookies.get("refresh_token")), response)


@router.post("/logout")
def logout(request: Request, response: Response, db=Depends(get_db)):
    check_origin(request)
    AuthService(db).logout(request.cookies.get("refresh_token"))
    response.delete_cookie("refresh_token", path="/api/v1/auth")
    return {"status": "ok"}


@router.get("/me")
def me(user=Depends(current_user)):
    return {"id": user.id, "email": user.email, "full_name": user.full_name}
