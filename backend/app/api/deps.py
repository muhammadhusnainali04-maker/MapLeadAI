from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core import rate_limit
from app.core.errors import AppError
from app.core.security import SESSION_COOKIE, decode_token
from app.database.session import get_db
from app.models import Lead, User
from sqlalchemy import select


def client_ip(request: Request) -> str:
    # Behind a reverse proxy this is the proxy's address; see the deployment notes.
    return request.client.host if request.client else "unknown"


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    decoded = decode_token(token) if token else None
    user = db.get(User, decoded[0]) if decoded else None
    if user is None or not user.is_active or user.token_version != decoded[1]:
        raise AppError(401, "Please sign in.")
    return user


def limit_user(name: str, limit: int, window: int):
    """Per-user rate limit for costly actions (searches, AI calls, exports)."""

    def dependency(user: User = Depends(get_current_user)) -> None:
        rate_limit.hit(f"{name}:user:{user.id}", limit, window)

    return dependency


def own_lead(db: Session, user: User, lead_id: int) -> Lead:
    lead = db.scalar(select(Lead).where(Lead.id == lead_id, Lead.user_id == user.id))
    if lead is None:
        raise AppError(404, "Lead not found.")
    return lead
