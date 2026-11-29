from datetime import datetime

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Index, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.session import Base
from app.database.types import UTCDateTime, utcnow

_HAS_ID = text("provider_place_id IS NOT NULL")


class Lead(Base):
    __tablename__ = "leads"
    __table_args__ = (
        # One row per provider business ID per user (only where the provider gave an ID).
        Index("uq_leads_user_provider_place", "user_id", "provider", "provider_place_id", unique=True,
              sqlite_where=_HAS_ID, postgresql_where=_HAS_ID),
        Index("ix_leads_user_created", "user_id", "created_at"),
        Index("ix_leads_user_status", "user_id", "status"),
        Index("ix_leads_phone_norm", "user_id", "phone_norm"),
        Index("ix_leads_name_norm", "user_id", "name_norm"),
        Index("ix_leads_user_ai_score", "user_id", "ai_score"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    search_id: Mapped[int | None] = mapped_column(ForeignKey("searches.id", ondelete="SET NULL"))

    provider: Mapped[str] = mapped_column(String(50))
    provider_place_id: Mapped[str | None] = mapped_column(String(255))

    name: Mapped[str] = mapped_column(String(255))
    category: Mapped[str | None] = mapped_column(String(255))
    phone: Mapped[str | None] = mapped_column(String(100))
    address: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(Text)
    maps_url: Mapped[str | None] = mapped_column(Text)
    rating: Mapped[float | None] = mapped_column(Float)
    business_status: Mapped[str | None] = mapped_column(String(50))

    # Normalized values used only for duplicate matching.
    name_norm: Mapped[str] = mapped_column(String(255))
    phone_norm: Mapped[str | None] = mapped_column(String(30))
    address_norm: Mapped[str | None] = mapped_column(Text)

    status: Mapped[str] = mapped_column(String(20), default="new")  # new|contacted|qualified|rejected
    verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # AI-generated fields. Kept separate from verified business data above.
    ai_score: Mapped[int | None] = mapped_column(Integer)
    ai_summary: Mapped[str | None] = mapped_column(Text)
    ai_reasons: Mapped[list | None] = mapped_column(JSON)
    ai_services: Mapped[list | None] = mapped_column(JSON)
    ai_category: Mapped[str | None] = mapped_column(String(100))
    ai_model: Mapped[str | None] = mapped_column(String(100))
    analyzed_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    # Facts read directly from the lead's website (not AI-generated).
    website_signals: Mapped[dict | None] = mapped_column(JSON)

    collected_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)


class LeadNote(Base):
    __tablename__ = "lead_notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
