from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, limit_user, own_lead
from app.core.config import get_settings
from app.core.errors import AppError
from app.database.session import get_db
from app.models import User
from app.schemas.api import AIStatus, LeadOut
from app.services.ai.groq_client import GroqClient
from app.services.ai.lead_intelligence import analyze_lead

router = APIRouter(tags=["ai"])


def get_groq() -> GroqClient | None:
    settings = get_settings()
    return GroqClient(settings.groq_api_key, settings.groq_model) if settings.groq_api_key else None


@router.get("/ai/status", response_model=AIStatus, dependencies=[Depends(get_current_user)])
def ai_status(groq: GroqClient | None = Depends(get_groq)):
    return AIStatus(configured=groq is not None, model=get_settings().groq_model)


@router.post("/leads/{lead_id}/analyze", response_model=LeadOut,
             dependencies=[Depends(limit_user("analyze", 20, 60))])
def analyze(lead_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user),
            groq: GroqClient | None = Depends(get_groq)):
    if groq is None:
        raise AppError(400, "AI analysis is not set up. Add GROQ_API_KEY to backend/.env and restart the backend.")
    return analyze_lead(db, own_lead(db, user, lead_id), groq)
