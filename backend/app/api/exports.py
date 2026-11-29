from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, limit_user
from app.core.errors import AppError
from app.database.session import get_db
from app.models import Export, Lead, User
from app.schemas.api import ExportCreate, ExportOut, LeadFilters
from app.services.export import service as exporter
from app.services.lead_management.service import apply_filters, ordered
from app.services.providers import registry

router = APIRouter(tags=["exports"])

MEDIA = {"csv": "text/csv; charset=utf-8",
         "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}


@router.post("/exports", dependencies=[Depends(limit_user("export", 20, 60))])
def create_export(payload: ExportCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    filters = payload.filters or LeadFilters()
    stmt = select(Lead)
    if payload.scope == "selected":
        if not payload.lead_ids:
            raise AppError(400, "Select at least one lead to export.")
        stmt = stmt.where(Lead.user_id == user.id, Lead.id.in_(payload.lead_ids))
        stmt = ordered(stmt, LeadFilters())
    elif payload.scope == "filtered":
        stmt = ordered(apply_filters(stmt, user.id, filters), filters)
    else:
        stmt = ordered(stmt.where(Lead.user_id == user.id), LeadFilters())

    # Only providers whose terms allow export.
    allowed = [p.name for p in registry.list_providers() if p.allows_export]
    leads = db.scalars(stmt.where(Lead.provider.in_(allowed))).all()
    if not leads:
        raise AppError(400, "There are no exportable leads for this selection.")

    data = exporter.to_csv_bytes(leads) if payload.format == "csv" else exporter.to_xlsx_bytes(leads)
    filename = exporter.make_filename(payload.format)
    db.add(Export(user_id=user.id, format=payload.format, scope=payload.scope,
                  row_count=len(leads), filename=filename))
    db.commit()
    return Response(content=data, media_type=MEDIA[payload.format],
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/exports", response_model=list[ExportOut])
def list_exports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(select(Export).where(Export.user_id == user.id)
                      .order_by(Export.created_at.desc()).limit(50)).all()
