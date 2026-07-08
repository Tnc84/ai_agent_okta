from fastapi import APIRouter, Depends

from okta_agent.api.dependencies.auth import require_permission
from okta_agent.domain.entities.actor import Actor

router = APIRouter()


@router.get("/admin/ping")
async def admin_ping(actor: Actor = Depends(require_permission("admin:tenant"))) -> dict[str, str]:
    return {"status": "ok", "tenant_id": actor.tenant_id}
