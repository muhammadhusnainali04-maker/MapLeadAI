from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, own_lead
from app.database.session import get_db
from app.models import LeadNote, User
from app.schemas.api import (LeadFilters, LeadOut, LeadPage, LeadStatus, LeadUpdate, NoteCreate, NoteOut,
                             SortField)
from app.services.lead_management.service import list_leads

router = APIRouter(tags=["leads"])


def lead_filters(q: str | None = None, status: LeadStatus | None = None, verified: bool | None = None,
                 search_id: int | None = None, min_score: int | None = Query(None, ge=0, le=100),
                 sort: SortField = "created_at",
                 order: Literal["asc", "desc"] = "desc") -> LeadFilters:
    return LeadFilters(q=(q or "").strip() or None, status=status, verified=verified,
                       search_id=search_id, min_score=min_score, sort=sort, order=order)


@router.get("/leads", response_model=LeadPage)
def get_leads(filters: LeadFilters = Depends(lead_filters), page: int = Query(1, ge=1),
              page_size: int = Query(25, ge=1, le=100), db: Session = Depends(get_db),
              user: User = Depends(get_current_user)):
    items, total = list_leads(db, user.id, filters, page, page_size)
    return LeadPage(items=items, total=total, page=page, page_size=page_size)


@router.patch("/leads/{lead_id}", response_model=LeadOut)
def update_lead(lead_id: int, payload: LeadUpdate, db: Session = Depends(get_db),
                user: User = Depends(get_current_user)):
    lead = own_lead(db, user, lead_id)
    for key, value in payload.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(lead, key, value)
    db.commit()
    return lead


@router.delete("/leads/{lead_id}", status_code=204)
def delete_lead(lead_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    db.delete(own_lead(db, user, lead_id))
    db.commit()
    return Response(status_code=204)


@router.get("/leads/{lead_id}/notes", response_model=list[NoteOut])
def get_notes(lead_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    own_lead(db, user, lead_id)
    return db.scalars(select(LeadNote).where(LeadNote.lead_id == lead_id)
                      .order_by(LeadNote.created_at.desc(), LeadNote.id.desc())).all()


@router.post("/leads/{lead_id}/notes", response_model=NoteOut, status_code=201)
def add_note(lead_id: int, payload: NoteCreate, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    own_lead(db, user, lead_id)
    note = LeadNote(lead_id=lead_id, body=payload.body)
    db.add(note)
    db.commit()
    return note
