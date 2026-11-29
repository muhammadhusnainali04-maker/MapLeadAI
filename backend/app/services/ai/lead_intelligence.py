from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Lead
from app.services.ai.groq_client import AIError, GroqClient
from app.services.ai.web import FetchError, extract, fetch_page


def analyze_lead(db: Session, lead: Lead, groq: GroqClient) -> Lead:
    if not lead.website:
        raise AppError(400, "This lead has no website to analyze.")
    try:
        page = fetch_page(lead.website)
    except FetchError as exc:
        raise AppError(502, f"Could not analyze the website. {exc}") from exc

    signals, text = extract(page.html, page.final_url)
    business = {"name": lead.name, "category": lead.category, "address": lead.address,
                "rating": lead.rating, "website": lead.website}
    try:
        out = groq.analyze(business, signals, text)
    except AIError as exc:
        raise AppError(502, str(exc)) from exc

    lead.website_signals = signals
    lead.ai_score, lead.ai_summary = out.quality_score, out.summary
    lead.ai_reasons, lead.ai_services, lead.ai_category = out.reasons, out.services, out.suggested_category
    lead.ai_model, lead.analyzed_at = groq.model, datetime.now(timezone.utc)
    db.commit()
    return lead
