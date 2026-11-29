from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Search, User
from app.schemas.api import SearchCreate, SearchResult
from app.services.lead_management.service import save_records
from app.services.providers import registry
from app.services.providers.base import ProviderError, SearchQuery


def run_search(db: Session, user: User, payload: SearchCreate) -> SearchResult:
    provider = registry.get_provider(payload.provider)
    if provider is None:
        raise AppError(400, "Unknown data provider.")
    if not provider.is_configured():
        raise AppError(400, f"{provider.label} is not configured. Add {provider.env_var} to backend/.env.")
    if not 1 <= payload.max_results <= provider.max_results_limit:
        raise AppError(400, f"{provider.label} supports 1 to {provider.max_results_limit} results per search.")

    search = Search(user_id=user.id, provider=provider.name, country=payload.country, city=payload.city,
                    category=payload.category, max_results=payload.max_results, status="running")
    db.add(search)
    db.commit()

    try:
        records = provider.search(SearchQuery(payload.country, payload.city, payload.category,
                                              payload.max_results))
    except ProviderError as exc:
        search.status, search.error_message = "failed", str(exc)
        search.completed_at = datetime.now(timezone.utc)
        db.commit()
        raise AppError(502, str(exc)) from exc

    saved = duplicates = 0
    if provider.allows_storage:
        saved, duplicates = save_records(db, user.id, search.id, records)
    search.status = "completed"
    search.results_count, search.saved_count, search.duplicate_count = len(records), saved, duplicates
    search.completed_at = datetime.now(timezone.utc)
    db.commit()
    return SearchResult(search=search, results=records, saved=saved, duplicates=duplicates,
                        storage_allowed=provider.allows_storage)
