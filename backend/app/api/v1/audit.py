import json

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.audit_service import list_user_audit_logs

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/logs")
async def get_audit_logs(
    user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    logs = await list_user_audit_logs(db, user.id)
    return {
        "logs": [
            {
                "id": entry.id,
                "action": entry.action,
                "resource_type": entry.resource_type,
                "resource_id": entry.resource_id,
                "project_id": entry.project_id,
                "details": json.loads(entry.details_json or "{}"),
                "created_at": entry.created_at,
            }
            for entry in logs
        ]
    }
