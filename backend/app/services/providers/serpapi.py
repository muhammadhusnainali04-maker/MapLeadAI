from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlparse

import httpx

from app.schemas.business import BusinessRecord
from app.services.providers.base import BusinessDataProvider, ProviderError, SearchQuery

URL = "https://serpapi.com/search.json"
MAX_PAGES = 6  # each page is 20 results and uses 1 search from your SerpApi plan


class SerpApiProvider(BusinessDataProvider):
    name = "serpapi"
    label = "SerpApi (Google Maps)"
    env_var = "SERPAPI_API_KEY"
    # Check SerpApi's terms and your own use case before relying on saving/exporting.
    allows_storage = True
    allows_export = True
    max_results_limit = 100
    policy_note = (
        "Every 20 results use 1 search from your SerpApi plan. "
        "Check SerpApi's terms to make sure your use of the data is allowed."
    )

    def search(self, query: SearchQuery) -> list[BusinessRecord]:
        records: list[BusinessRecord] = []
        seen: set[str] = set()
        params = {
            "engine": "google_maps", "type": "search", "hl": "en",
            "q": f"{query.category} in {query.city}, {query.country}",
            "api_key": self.api_key or "",
        }
        try:
            with self._client() as client:
                for _ in range(MAX_PAGES):
                    response = client.get(URL, params=params)
                    self._check(response)
                    data = response.json()

                    error = data.get("error")
                    if error:
                        text = str(error).lower()
                        if "hasn't returned any results" in text or "no results" in text:
                            break  # a search with no matches is not a failure
                        if "api key" in text:
                            raise ProviderError("SerpApi rejected the API key.")
                        if "run out" in text or "out of searches" in text:
                            raise ProviderError("Your SerpApi searches for this month are used up.")
                        raise ProviderError("SerpApi could not complete the search.")

                    items = data.get("local_results") or (
                        [data["place_results"]] if data.get("place_results") else [])
                    for item in items:
                        place_id = item.get("place_id") or item.get("data_id")
                        if not item.get("title") or (place_id and place_id in seen):
                            continue
                        if place_id:
                            seen.add(place_id)
                        records.append(self._normalize(item, place_id))

                    next_url = (data.get("serpapi_pagination") or {}).get("next")
                    if len(records) >= query.max_results or not items or not next_url:
                        break
                    # Follow SerpApi's own "next page" parameters (they include the map position).
                    params = dict(parse_qsl(urlparse(next_url).query))
                    if not params.get("ll") or not params.get("start"):
                        break  # SerpApi needs map coordinates (ll) to paginate; without them, stop here
                    params.update(engine="google_maps", api_key=self.api_key or "")
        except httpx.HTTPError:
            raise ProviderError("Could not reach SerpApi.") from None
        except ValueError:
            raise ProviderError("SerpApi returned an unreadable answer.") from None
        return records[: query.max_results]

    def _normalize(self, item: dict, place_id: str | None) -> BusinessRecord:
        category = item.get("type") or next(iter(item.get("types") or []), None)
        if item.get("permanently_closed"):
            status = "CLOSED_PERMANENTLY"
        elif item.get("temporarily_closed"):
            status = "CLOSED_TEMPORARILY"
        else:
            status = None
        return BusinessRecord(
            provider=self.name,
            provider_place_id=place_id,
            name=item["title"],
            category=category,
            phone=item.get("phone"),
            address=item.get("address"),
            website=item.get("website"),
            maps_url=f"https://www.google.com/maps/place/?q=place_id:{item['place_id']}" if item.get("place_id") else None,
            rating=item.get("rating"),
            business_status=status,
            collected_at=datetime.now(timezone.utc),
        )
