from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx

from app.schemas.business import BusinessRecord


class ProviderError(Exception):
    """Raised when a provider fails. Messages are safe to show to users (no keys)."""


@dataclass(frozen=True)
class SearchQuery:
    country: str
    city: str
    category: str
    max_results: int


class BusinessDataProvider(ABC):
    """Contract every data source must follow. The rest of the app only uses this."""

    name: str
    label: str
    env_var: str
    allows_storage: bool  # may results be saved to our database?
    allows_export: bool  # may saved results be exported?
    max_results_limit: int
    policy_note: str

    def __init__(self, api_key: str | None = None, transport: httpx.BaseTransport | None = None):
        self.api_key = api_key
        self.transport = transport  # lets tests inject a fake HTTP layer

    def is_configured(self) -> bool:
        return bool(self.api_key)

    @abstractmethod
    def search(self, query: SearchQuery) -> list[BusinessRecord]:
        """Return normalized records, honoring query.max_results."""

    def get_details(self, provider_place_id: str) -> BusinessRecord:
        raise ProviderError(f"{self.label} does not support detail lookups yet.")

    def _client(self) -> httpx.Client:
        return httpx.Client(timeout=90, transport=self.transport)

    @staticmethod
    def _check(response: httpx.Response) -> None:
        code = response.status_code
        if code in (401, 403):
            raise ProviderError("The provider rejected the API key, or access is not enabled for it.")
        if code == 429:
            raise ProviderError("The provider rate limit was reached. Try again later.")
        if code >= 400:
            raise ProviderError(f"The provider returned an error (HTTP {code}).")
