from fastapi import APIRouter, Depends

from okta_agent.api.dependencies.auth import get_current_actor
from okta_agent.domain.entities.actor import Actor
from okta_agent.schemas.auth import ActorResponse

router = APIRouter()


@router.get("/auth/whoami", response_model=ActorResponse)
async def whoami(actor: Actor = Depends(get_current_actor)) -> ActorResponse:
    return ActorResponse.model_validate(actor.model_dump())
