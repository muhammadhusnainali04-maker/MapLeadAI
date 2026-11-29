from datetime import datetime, timezone

import httpx

from app.schemas.business import BusinessRecord
from app.services.providers.base import BusinessDataProvider, ProviderError, SearchQuery

URL = "https://api.app.outscraper.com/maps/search-v3"


class OutscraperProvider(BusinessDataProvider):
    name = "outscraper"
    label = "Outscraper"
    env_var = "OUTSCRAPER_API_KEY"
    # Confirm your Outscraper plan and its terms allow your intended use before relying on this.
    allows_storage = True
    allows_export = True
    max_results_limit = 200
    policy_note = "Check that your Outscraper plan and terms allow your intended use of the data."

    def search(self, query: SearchQuery) -> list[BusinessRecord]:
        params = {
            "query": f"{query.category}, {query.city}, {query.country}",
            "limit": query.max_results,
            "async": "false",
        }
        try:
            with self._client() as client:
                response = client.get(URL, params=params, headers={"X-API-KEY": self.api_key or ""})
                self._check(response)
                payload = response.json()
        except httpx.HTTPError:
            raise ProviderError("Could not reach Outscraper.") from None

        if payload.get("status") == "Pending":
            raise ProviderError("Outscraper is still processing this search. Try fewer results.")

        records: list[BusinessRecord] = []
        for batch in payload.get("data", []):
            for item in batch:
                if item.get("name"):
                    records.append(self._normalize(item))
        return records[: query.max_results]

    def _normalize(self, item: dict) -> BusinessRecord:
        return BusinessRecord(
            provider=self.name,
            provider_place_id=item.get("place_id") or item.get("google_id"),
            name=item["name"],
            category=item.get("type") or item.get("category"),
            phone=item.get("phone"),
            address=item.get("full_address"),
            website=item.get("site"),
            maps_url=item.get("location_link"),
            rating=item.get("rating"),
            business_status=item.get("business_status"),
            collected_at=datetime.now(timezone.utc),
        )
