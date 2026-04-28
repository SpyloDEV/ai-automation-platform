from typing import Any

from fastapi import APIRouter, Request

from app.api.dependencies import DbSession
from app.core.config import get_settings
from app.schemas.execution import WebhookRunResponse
from app.services.webhook_service import WebhookService
from app.workers.tasks import execute_workflow

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/{workflow_id}/{secret}", response_model=WebhookRunResponse)
async def receive_webhook(
    workflow_id: str,
    secret: str,
    request: Request,
    session: DbSession,
) -> WebhookRunResponse:
    payload: dict[str, Any] = await request.json()
    execution = await WebhookService(session).receive_webhook(
        workflow_id=workflow_id,
        secret=secret,
        payload=payload,
    )
    await session.commit()
    if get_settings().enable_background_jobs:
        execute_workflow.delay(execution.id)
    return WebhookRunResponse(execution_id=execution.id, status=execution.status)
