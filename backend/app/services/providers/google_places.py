from datetime import datetime, timezone

import httpx

from app.schemas.business import BusinessRecord
from app.services.providers.base import BusinessDataProvider, ProviderError, SearchQuery

URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = (
    "places.id,places.displayName,places.formattedAddress,places.nationalPhoneNumber,"
    "places.websiteUri,places.rating,places.googleMapsUri,places.businessStatus,"
    "places.primaryTypeDisplayName,nextPageToken"
)


class GooglePlacesProvider(BusinessDataProvider):
    name = "google_places"
    label = "Google Places API"
    env_var = "GOOGLE_PLACES_API_KEY"
    # Google's terms limit storing Places content, so results are shown but not saved/exported.
    allows_storage = False
    allows_export = False
    max_results_limit = 60  # Text Search returns at most 3 pages of 20
    policy_note = "Results can be viewed here but not saved or exported, per Google Places terms."

    def search(self, query: SearchQuery) -> list[BusinessRecord]:
        records: list[BusinessRecord] = []
        token: str | None = None
        headers = {"X-Goog-Api-Key": self.api_key or "", "X-Goog-FieldMask": FIELDS}
        try:
            with self._client() as client:
                while len(records) < query.max_results:
                    body = {
                        "textQuery": f"{query.category} in {query.city}, {query.country}",
                        "pageSize": min(20, query.max_results - len(records)),
                    }
                    if token:
                        body["pageToken"] = token
                    response = client.post(URL, json=body, headers=headers)
                    self._check(response)
                    data = response.json()
                    records += [self._normalize(p) for p in data.get("places", [])]
                    token = data.get("nextPageToken")
                    if not token:
                        break
        except httpx.HTTPError:
            raise ProviderError("Could not reach Google Places.") from None
        return records[: query.max_results]

    def _normalize(self, p: dict) -> BusinessRecord:
        return BusinessRecord(
            provider=self.name,
            provider_place_id=p.get("id"),
            name=(p.get("displayName") or {}).get("text") or "Unnamed business",
            category=(p.get("primaryTypeDisplayName") or {}).get("text"),
            phone=p.get("nationalPhoneNumber"),
            address=p.get("formattedAddress"),
            website=p.get("websiteUri"),
            maps_url=p.get("googleMapsUri"),
            rating=p.get("rating"),
            business_status=p.get("businessStatus"),
            collected_at=datetime.now(timezone.utc),
        )
