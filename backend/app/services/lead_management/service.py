import re
import unicodedata
from collections import Counter
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from app.models import Export, Lead, Search
from app.schemas.api import ActivityItem, DayCount, LeadFilters, StatsOut
from app.schemas.business import BusinessRecord


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w\s]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def normalize_phone(value: str | None) -> str | None:
    digits = re.sub(r"\D", "", value or "")
    return digits[-10:] if len(digits) >= 7 else None  # ignore country code / leading zero


def find_duplicate(db: Session, user_id: int, rec: BusinessRecord) -> Lead | None:
    """A lead is a duplicate only if one of these strict rules matches.
    Similar names alone are never enough."""
    base = select(Lead).where(Lead.user_id == user_id).limit(1)
    name_norm = normalize_text(rec.name)
    phone_norm = normalize_phone(rec.phone)
    address_norm = normalize_text(rec.address)

    if rec.provider_place_id:  # 1) same provider business ID
        hit = db.scalar(base.where(Lead.provider == rec.provider,
                                   Lead.provider_place_id == rec.provider_place_id))
        if hit:
            return hit
    if phone_norm and name_norm:  # 2) same phone AND same name
        hit = db.scalar(base.where(Lead.phone_norm == phone_norm, Lead.name_norm == name_norm))
        if hit:
            return hit
    if name_norm and address_norm:  # 3) same name AND same address
        hit = db.scalar(base.where(Lead.name_norm == name_norm, Lead.address_norm == address_norm))
        if hit:
            return hit
    return None


def save_records(db: Session, user_id: int, search_id: int, records: list[BusinessRecord]) -> tuple[int, int]:
    saved = duplicates = 0
    for rec in records:
        if find_duplicate(db, user_id, rec):
            duplicates += 1
            continue
        db.add(Lead(
            user_id=user_id, search_id=search_id,
            provider=rec.provider, provider_place_id=rec.provider_place_id,
            name=rec.name, category=rec.category, phone=rec.phone, address=rec.address,
            website=rec.website, maps_url=rec.maps_url, rating=rec.rating,
            business_status=rec.business_status, collected_at=rec.collected_at,
            name_norm=normalize_text(rec.name), phone_norm=normalize_phone(rec.phone),
            address_norm=normalize_text(rec.address) or None,
        ))
        db.flush()  # so later records in this batch see this one
        saved += 1
    return saved, duplicates


SORT_COLUMNS = {
    "name": Lead.name, "category": Lead.category, "rating": Lead.rating,
    "status": Lead.status, "created_at": Lead.created_at, "ai_score": Lead.ai_score,
}


def apply_filters(stmt: Select, user_id: int, f: LeadFilters) -> Select:
    stmt = stmt.where(Lead.user_id == user_id)
    if f.q:
        like = "%" + f.q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        stmt = stmt.where(or_(*[c.ilike(like, escape="\\") for c in
                                (Lead.name, Lead.category, Lead.address, Lead.phone)]))
    if f.status:
        stmt = stmt.where(Lead.status == f.status)
    if f.verified is not None:
        stmt = stmt.where(Lead.verified == f.verified)
    if f.search_id is not None:
        stmt = stmt.where(Lead.search_id == f.search_id)
    if f.min_score is not None:
        stmt = stmt.where(Lead.ai_score >= f.min_score)
    return stmt


def ordered(stmt: Select, f: LeadFilters) -> Select:
    col = SORT_COLUMNS[f.sort]
    col = col.asc().nulls_last() if f.order == "asc" else col.desc().nulls_last()
    return stmt.order_by(col, Lead.id.desc())


def list_leads(db: Session, user_id: int, f: LeadFilters, page: int, page_size: int):
    base = apply_filters(select(Lead), user_id, f)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    items = db.scalars(ordered(base, f).limit(page_size).offset((page - 1) * page_size)).all()
    return items, total


def get_stats(db: Session, user_id: int) -> StatsOut:
    def count(stmt):
        return db.scalar(stmt) or 0

    total_leads = count(select(func.count()).select_from(Lead).where(Lead.user_id == user_id))
    verified = count(select(func.count()).select_from(Lead)
                     .where(Lead.user_id == user_id, Lead.verified.is_(True)))
    total_searches = count(select(func.count()).select_from(Search).where(Search.user_id == user_id))
    exported = count(select(func.coalesce(func.sum(Export.row_count), 0)).where(Export.user_id == user_id))

    activity: list[ActivityItem] = []
    for s in db.scalars(select(Search).where(Search.user_id == user_id)
                        .order_by(Search.created_at.desc()).limit(6)):
        activity.append(ActivityItem(type="search", title=f"{s.category} in {s.city}",
                                     detail=f"{s.results_count} results ({s.status})", at=s.created_at))
    for e in db.scalars(select(Export).where(Export.user_id == user_id)
                        .order_by(Export.created_at.desc()).limit(6)):
        activity.append(ActivityItem(type="export", title=e.filename,
                                     detail=f"{e.row_count} leads as {e.format.upper()}", at=e.created_at))
    activity.sort(key=lambda a: a.at, reverse=True)

    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=13)
    created = db.scalars(select(Lead.created_at).where(
        Lead.user_id == user_id, Lead.created_at >= datetime.combine(start, time.min, tzinfo=timezone.utc))).all()
    per_day = Counter(c.date() for c in created)
    acquisition = [DayCount(date=(start + timedelta(days=i)).isoformat(),
                            count=per_day.get(start + timedelta(days=i), 0)) for i in range(14)]

    return StatsOut(total_leads=total_leads, total_searches=total_searches, verified_leads=verified,
                    exported_leads=exported, recent_activity=activity[:8], acquisition=acquisition)
