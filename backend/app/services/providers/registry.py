from functools import lru_cache

from app.core.config import get_settings
from app.services.providers.base import BusinessDataProvider
from app.services.providers.google_places import GooglePlacesProvider
from app.services.providers.outscraper import OutscraperProvider
from app.services.providers.serpapi import SerpApiProvider


@lru_cache
def _providers() -> dict[str, BusinessDataProvider]:
    s = get_settings()
    items = [SerpApiProvider(s.serpapi_api_key), OutscraperProvider(s.outscraper_api_key),
             GooglePlacesProvider(s.google_places_api_key)]
    return {p.name: p for p in items}


def get_provider(name: str) -> BusinessDataProvider | None:
    return _providers().get(name)


def list_providers() -> list[BusinessDataProvider]:
    return list(_providers().values())