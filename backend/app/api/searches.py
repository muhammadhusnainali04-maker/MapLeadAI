from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, limit_user
from app.database.session import get_db
from app.models import Search, User
from app.schemas.api import SearchCreate, SearchOut, SearchResult
from app.services.lead_management.search_service import run_search

router = APIRouter(tags=["searches"])


@router.post("/searches", response_model=SearchResult, dependencies=[Depends(limit_user("search", 10, 60))])
def create_search(payload: SearchCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return run_search(db, user, payload)


@router.get("/searches", response_model=list[SearchOut])
def list_searches(limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    return db.scalars(select(Search).where(Search.user_id == user.id)
                      .order_by(Search.created_at.desc()).limit(limit)).all()
