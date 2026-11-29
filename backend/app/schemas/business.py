from datetime import datetime

from pydantic import BaseModel


class BusinessRecord(BaseModel):
    """Normalized business record returned by every provider."""

    provider: str
    provider_place_id: str | None = None
    name: str
    category: str | None = None
    phone: str | None = None
    address: str | None = None
    website: str | None = None
    maps_url: str | None = None
    rating: float | None = None
    business_status: str | None = None
    collected_at: datetime
