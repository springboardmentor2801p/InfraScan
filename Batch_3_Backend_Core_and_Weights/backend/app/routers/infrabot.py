"""
Isolated optional router for the InfraBot assistant (/api/infrabot/*).
Safe to disable via ENABLE_INFRABOT=false or runtime Admin toggle without
impacting any core InfraScan routes or workflows.
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.auth import get_current_user, roles_allowed
from app.models import User
from app.services import infrabot_service

router = APIRouter(prefix="/infrabot", tags=["InfraBot (Optional)"])


class InfraBotChatIn(BaseModel):
    message: str
    context: Optional[Dict[str, Any]] = None


class InfraBotToggleIn(BaseModel):
    enabled: bool


@router.get("/status")
def infrabot_status():
    return infrabot_service.get_status()


@router.post("/chat")
def infrabot_chat(
    data: InfraBotChatIn,
    user: User = Depends(get_current_user),
):
    return infrabot_service.answer_query(
        message=data.message,
        user_role=user.role,
        context=data.context,
    )


@router.post("/toggle")
def infrabot_toggle(
    data: InfraBotToggleIn,
    admin: User = Depends(roles_allowed("ADMIN")),
):
    infrabot_service.set_runtime_enabled(data.enabled)
    return infrabot_service.get_status()
