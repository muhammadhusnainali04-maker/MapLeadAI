from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import client_ip, get_current_user
from app.core import rate_limit
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (DUMMY_HASH, SESSION_COOKIE, create_token, hash_password, verify_password)
from app.database.session import get_db
from app.models import User
from app.schemas.auth import AuthConfig, LoginIn, PasswordChange, ProfileUpdate, RegisterIn, UserOut

router = APIRouter(tags=["auth"])


def _start_session(response: Response, user: User) -> None:
    settings = get_settings()
    response.set_cookie(SESSION_COOKIE, create_token(user.id, user.token_version),
                        max_age=settings.access_token_hours * 3600, httponly=True,
                        samesite="lax", secure=settings.cookie_secure, path="/")


@router.get("/auth/config", response_model=AuthConfig)
def auth_config():
    return AuthConfig(registration_open=get_settings().allow_registration)


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(payload: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    if not get_settings().allow_registration:
        raise AppError(403, "Registration is closed.")
    rate_limit.hit(f"register:ip:{client_ip(request)}", 10, 3600)
    user = User(email=payload.email, full_name=payload.full_name or None,
                hashed_password=hash_password(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "An account with this email already exists.") from None
    _start_session(response, user)
    return user


@router.post("/auth/login", response_model=UserOut)
def login(payload: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    rate_limit.hit(f"login:ip:{client_ip(request)}", 10, 60)
    rate_limit.hit(f"login:email:{payload.email}", 10, 900)
    user = db.scalar(select(User).where(User.email == payload.email))
    valid = verify_password(payload.password, user.hashed_password if user else DUMMY_HASH)
    if user is None or not valid or not user.is_active:  # same message for every failure
        raise AppError(401, "Incorrect email or password.")
    _start_session(response, user)
    return user


@router.post("/auth/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.status_code = 204
    return response


@router.get("/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/auth/me", response_model=UserOut)
def update_profile(payload: ProfileUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    user.full_name = payload.full_name or None
    db.commit()
    return user


@router.post("/auth/change-password", status_code=204)
def change_password(payload: PasswordChange, response: Response, db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    rate_limit.hit(f"password:user:{user.id}", 5, 900)
    if not verify_password(payload.current_password, user.hashed_password):
        raise AppError(400, "Your current password is not correct.")
    user.hashed_password = hash_password(payload.new_password)
    user.token_version += 1  # signs out every other device
    db.commit()
    _start_session(response, user)
    response.status_code = 204
    return response
