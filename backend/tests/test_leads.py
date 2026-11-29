import io

from openpyxl import load_workbook

from app.services.lead_management.service import find_duplicate, normalize_phone, save_records
from app.models import Search, User
from tests.conftest import rec

SEARCH = {"provider": "fake", "country": "Pakistan", "city": "Lahore", "category": "Real Estate", "max_results": 10}


def new_user_and_search(db):
    user = User(email="t@example.com", hashed_password="x")
    db.add(user)
    db.flush()
    search = Search(user_id=user.id, provider="fake", country="c", city="c", category="c", max_results=1)
    db.add(search)
    db.flush()
    return user, search


# ---------- duplicate rules ----------
def test_duplicate_by_provider_id(db):
    user, s = new_user_and_search(db)
    save_records(db, user.id, s.id, [rec("Alpha", provider_place_id="id1")])
    assert find_duplicate(db, user.id, rec("Totally different name", provider_place_id="id1"))
    assert not find_duplicate(db, user.id, rec("Alpha", provider_place_id="id2"))


def test_duplicate_by_phone_and_name_ignores_formatting(db):
    user, s = new_user_and_search(db)
    save_records(db, user.id, s.id, [rec("Alpha Estates", phone="0300-1234567")])
    assert find_duplicate(db, user.id, rec("alpha  estates!", phone="+92 300 1234567"))


def test_similar_names_are_not_duplicates(db):
    user, s = new_user_and_search(db)
    save_records(db, user.id, s.id, [rec("Alpha Estates", address="1 Road", phone="0300-1234567")])
    assert not find_duplicate(db, user.id, rec("Alpha Estate", address="2 Road", phone="0321-7654321"))
    assert not find_duplicate(db, user.id, rec("Alpha Estates", address="2 Road", phone="0321-7654321"))


def test_duplicates_are_per_user(db):
    user, s = new_user_and_search(db)
    other = User(email="o@example.com", hashed_password="x")
    db.add(other)
    db.flush()
    save_records(db, user.id, s.id, [rec("Alpha", provider_place_id="id1")])
    assert not find_duplicate(db, other.id, rec("Alpha", provider_place_id="id1"))


def test_phone_normalizer():
    assert normalize_phone("+92 (300) 123-4567") == "3001234567"
    assert normalize_phone("123") is None


# ---------- search flow ----------
def test_search_saves_and_skips_duplicates(client, fake):
    fake["fake"].records = [rec("Zq One", provider_place_id="a"), rec("Zq Two", provider_place_id="b")]
    first = client.post("/api/searches", json=SEARCH).json()
    assert (first["saved"], first["duplicates"], first["storage_allowed"]) == (2, 0, True)
    second = client.post("/api/searches", json=SEARCH).json()
    assert (second["saved"], second["duplicates"]) == (0, 2)
    assert second["search"]["status"] == "completed"


def test_search_with_non_storing_provider_saves_nothing(client, fake):
    fake["nostore"].records = [rec("Zq Hidden", provider="nostore", provider_place_id="n1")]
    body = client.post("/api/searches", json={**SEARCH, "provider": "nostore"}).json()
    assert body["saved"] == 0 and body["storage_allowed"] is False and len(body["results"]) == 1
    leads = client.get("/api/leads", params={"q": "Zq Hidden"}).json()
    assert leads["total"] == 0


def test_provider_failure_is_recorded(client, fake):
    fake["fake"].error = "Provider exploded"
    r = client.post("/api/searches", json=SEARCH)
    assert r.status_code == 502 and r.json()["detail"] == "Provider exploded"
    history = client.get("/api/searches").json()
    assert history[0]["status"] == "failed" and history[0]["error_message"] == "Provider exploded"


def test_search_validation_and_limits(client, fake):
    assert client.post("/api/searches", json={**SEARCH, "city": " "}).status_code == 422
    assert client.post("/api/searches", json={**SEARCH, "max_results": 999}).status_code == 400
    assert client.post("/api/searches", json={**SEARCH, "provider": "nope"}).status_code == 400


def test_unconfigured_provider_is_rejected(client, fake):
    fake["fake"].api_key = None
    r = client.post("/api/searches", json=SEARCH)
    assert r.status_code == 400 and "FAKE_KEY" in r.json()["detail"]


# ---------- leads: filter, sort, paginate, update, notes ----------
def seed(client, fake):
    fake["fake"].records = [rec(f"Zq {n}", provider_place_id=f"id{n}", rating=float(n), category="Cafe")
                            for n in range(1, 6)]
    return client.post("/api/searches", json=SEARCH).json()["search"]["id"]


def test_filter_sort_and_paginate(client, fake):
    sid = seed(client, fake)
    page = client.get("/api/leads", params={"search_id": sid, "sort": "rating", "order": "desc",
                                             "page": 1, "page_size": 2}).json()
    assert page["total"] == 5 and [l["name"] for l in page["items"]] == ["Zq 5", "Zq 4"]
    assert client.get("/api/leads", params={"search_id": sid, "q": "zq 3"}).json()["total"] == 1
    assert client.get("/api/leads", params={"search_id": sid, "q": "100%"}).json()["total"] == 0
    assert client.get("/api/leads", params={"sort": "password"}).status_code == 422


def test_update_status_verified_and_delete(client, fake):
    sid = seed(client, fake)
    lead = client.get("/api/leads", params={"search_id": sid}).json()["items"][0]
    r = client.patch(f"/api/leads/{lead['id']}", json={"status": "qualified", "verified": True})
    assert r.json()["status"] == "qualified" and r.json()["verified"] is True
    assert client.patch(f"/api/leads/{lead['id']}", json={"status": "bogus"}).status_code == 422
    assert client.get("/api/leads", params={"search_id": sid, "verified": True}).json()["total"] == 1
    assert client.delete(f"/api/leads/{lead['id']}").status_code == 204
    assert client.patch(f"/api/leads/{lead['id']}", json={"verified": True}).status_code == 404


def test_notes(client, fake):
    sid = seed(client, fake)
    lead_id = client.get("/api/leads", params={"search_id": sid}).json()["items"][0]["id"]
    assert client.post(f"/api/leads/{lead_id}/notes", json={"body": "  "}).status_code == 422
    client.post(f"/api/leads/{lead_id}/notes", json={"body": "Call on Monday"})
    notes = client.get(f"/api/leads/{lead_id}/notes").json()
    assert [n["body"] for n in notes] == ["Call on Monday"]
    assert client.get("/api/leads/999999999/notes").status_code == 404


def test_stats_change(client, fake):
    before = client.get("/api/stats").json()
    seed(client, fake)
    after = client.get("/api/stats").json()
    assert after["total_leads"] == before["total_leads"] + 5
    assert after["total_searches"] == before["total_searches"] + 1
    assert len(after["acquisition"]) == 14 and after["recent_activity"][0]["type"] == "search"


# ---------- exports ----------
def test_csv_export_scopes_history_and_formula_safety(client, fake):
    fake["fake"].records = [rec("Zq Safe", provider_place_id="s1", phone="+92 300 1234567"),
                            rec("=HYPERLINK(\"http://evil\")", provider_place_id="s2")]
    sid = client.post("/api/searches", json=SEARCH).json()["search"]["id"]
    leads = client.get("/api/leads", params={"search_id": sid}).json()["items"]

    r = client.post("/api/exports", json={"format": "csv", "scope": "filtered", "filters": {"search_id": sid}})
    text = r.content.decode("utf-8-sig")
    assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
    assert text.splitlines()[0].startswith("Business name,Category,Phone")
    assert "Zq Safe" in text and "+92 300 1234567" in text
    assert "\n=HYPERLINK" not in text and "'=HYPERLINK" in text

    one = client.post("/api/exports", json={"format": "csv", "scope": "selected", "lead_ids": [leads[0]["id"]]})
    assert len(one.content.decode("utf-8-sig").strip().splitlines()) == 2  # header + 1 row

    history = client.get("/api/exports").json()
    assert history[0]["scope"] == "selected" and history[0]["row_count"] == 1
    assert history[1]["row_count"] == 2


def test_xlsx_export_opens(client, fake):
    sid = seed(client, fake)
    r = client.post("/api/exports", json={"format": "xlsx", "scope": "filtered", "filters": {"search_id": sid}})
    sheet = load_workbook(io.BytesIO(r.content)).active
    assert sheet.max_row == 6 and sheet["A1"].value == "Business name"


def test_export_errors(client, fake):
    assert client.post("/api/exports", json={"format": "csv", "scope": "selected", "lead_ids": []}).status_code == 400
    r = client.post("/api/exports", json={"format": "csv", "scope": "filtered",
                                          "filters": {"q": "no-such-business-xyz"}})
    assert r.status_code == 400
    assert client.post("/api/exports", json={"format": "pdf", "scope": "all"}).status_code == 422
