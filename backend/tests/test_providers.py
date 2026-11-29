import json

import httpx
import pytest

from app.services.providers.base import ProviderError, SearchQuery
from app.services.providers.google_places import GooglePlacesProvider
from app.services.providers.outscraper import OutscraperProvider

Q = SearchQuery(country="Pakistan", city="Lahore", category="Real Estate", max_results=3)


def place(n):
    return {"id": f"p{n}", "displayName": {"text": f"Agency {n}"}, "formattedAddress": f"{n} Mall Road",
            "nationalPhoneNumber": f"042 111 {n}", "rating": 4.5, "googleMapsUri": f"https://maps/{n}",
            "primaryTypeDisplayName": {"text": "Real estate agency"}, "businessStatus": "OPERATIONAL"}


def test_google_paginates_and_normalizes():
    calls = []

    def handler(request):
        body = json.loads(request.content)
        calls.append((body, request.headers["X-Goog-Api-Key"]))
        if "pageToken" not in body:
            return httpx.Response(200, json={"places": [place(1), place(2)], "nextPageToken": "t2"})
        return httpx.Response(200, json={"places": [place(3), place(4)]})

    provider = GooglePlacesProvider("secret-key", transport=httpx.MockTransport(handler))
    records = provider.search(Q)

    assert [r.name for r in records] == ["Agency 1", "Agency 2", "Agency 3"]  # trimmed to max_results
    assert records[0].provider_place_id == "p1" and records[0].category == "Real estate agency"
    assert calls[0][0]["textQuery"] == "Real Estate in Lahore, Pakistan"
    assert calls[1][0]["pageSize"] == 1 and calls[1][1] == "secret-key"


def test_google_error_does_not_leak_key():
    provider = GooglePlacesProvider("secret-key", transport=httpx.MockTransport(lambda r: httpx.Response(403)))
    with pytest.raises(ProviderError) as exc:
        provider.search(Q)
    assert "secret-key" not in str(exc.value)


def test_outscraper_normalizes_and_skips_nameless():
    payload = {"data": [[
        {"name": "Alpha Estates", "type": "Real estate agency", "phone": "+92 300 1234567",
         "site": "https://alpha.example", "rating": 4.1, "full_address": "Lahore", "place_id": "abc",
         "business_status": "OPERATIONAL", "location_link": "https://maps/abc"},
        {"phone": "no name here"},
    ]]}
    provider = OutscraperProvider("k", transport=httpx.MockTransport(lambda r: httpx.Response(200, json=payload)))
    records = provider.search(Q)
    assert len(records) == 1
    assert records[0].website == "https://alpha.example" and records[0].provider_place_id == "abc"


def test_rate_limit_message():
    provider = OutscraperProvider("k", transport=httpx.MockTransport(lambda r: httpx.Response(429)))
    with pytest.raises(ProviderError, match="rate limit"):
        provider.search(Q)


def test_provider_not_configured():
    assert GooglePlacesProvider(None).is_configured() is False
