from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.business import BusinessRecord

Text100 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
LeadStatus = Literal["new", "contacted", "qualified", "rejected"]
SortField = Literal["name", "category", "rating", "status", "created_at", "ai_score"]


class ProviderOut(BaseModel):
    name: str
    label: str
    configured: bool
    env_var: str
    allows_storage: bool
    allows_export: bool
    max_results_limit: int
    policy_note: str


class SearchCreate(BaseModel):
    provider: str
    country: Text100
    city: Text100
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    max_results: int = 20

    model_config = ConfigDict(json_schema_extra={"example": {
        "provider": "outscraper", "country": "Pakistan", "city": "Lahore",
        "category": "Real Estate", "max_results": 50}})


class SearchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider: str
    country: str
    city: str
    category: str
    max_results: int
    status: str
    results_count: int
    saved_count: int
    duplicate_count: int
    error_message: str | None
    created_at: datetime
    completed_at: datetime | None


class SearchResult(BaseModel):
    search: SearchOut
    results: list[BusinessRecord]
    saved: int
    duplicates: int
    storage_allowed: bool


class LeadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    search_id: int | None
    provider: str
    name: str
    category: str | None
    phone: str | None
    address: str | None
    website: str | None
    maps_url: str | None
    rating: float | None
    business_status: str | None
    status: str
    verified: bool
    collected_at: datetime
    created_at: datetime
    # AI-generated (estimates, not verified facts)
    ai_score: int | None = None
    ai_summary: str | None = None
    ai_reasons: list[str] | None = None
    ai_services: list[str] | None = None
    ai_category: str | None = None
    ai_model: str | None = None
    analyzed_at: datetime | None = None
    # Read directly from the lead's website
    website_signals: dict | None = None


class LeadPage(BaseModel):
    items: list[LeadOut]
    total: int
    page: int
    page_size: int


class LeadUpdate(BaseModel):
    status: LeadStatus | None = None
    verified: bool | None = None


class NoteCreate(BaseModel):
    body: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lead_id: int
    body: str
    created_at: datetime


class LeadFilters(BaseModel):
    q: str | None = None
    status: LeadStatus | None = None
    verified: bool | None = None
    search_id: int | None = None
    min_score: int | None = Field(default=None, ge=0, le=100)
    sort: SortField = "created_at"
    order: Literal["asc", "desc"] = "desc"


class ExportCreate(BaseModel):
    format: Literal["csv", "xlsx"]
    scope: Literal["selected", "filtered", "all"]
    lead_ids: list[int] | None = None
    filters: LeadFilters | None = None


class ExportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    format: str
    scope: str
    row_count: int
    filename: str
    created_at: datetime


class ActivityItem(BaseModel):
    type: Literal["search", "export"]
    title: str
    detail: str
    at: datetime


class DayCount(BaseModel):
    date: str
    count: int


class StatsOut(BaseModel):
    total_leads: int
    total_searches: int
    verified_leads: int
    exported_leads: int
    recent_activity: list[ActivityItem]
    acquisition: list[DayCount]


class AIStatus(BaseModel):
    configured: bool
    model: str
