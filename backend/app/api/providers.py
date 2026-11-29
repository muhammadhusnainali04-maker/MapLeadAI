from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.schemas.api import ProviderOut
from app.services.providers import registry

router = APIRouter(tags=["providers"], dependencies=[Depends(get_current_user)])


@router.get("/providers", response_model=list[ProviderOut])
def providers():
    return [ProviderOut(name=p.name, label=p.label, configured=p.is_configured(), env_var=p.env_var,
                        allows_storage=p.allows_storage, allows_export=p.allows_export,
                        max_results_limit=p.max_results_limit, policy_note=p.policy_note)
            for p in registry.list_providers()]
