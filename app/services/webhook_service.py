from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, RateLimitError, ValidationAppError
from app.models.enums import TriggerType, WorkflowStatus
from app.models.execution import WorkflowExecution
from app.repositories.workflows import WorkflowRepository
from app.services.execution_service import ExecutionService
from app.utils.rate_limit import webhook_rate_limiter


class WebhookService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.workflows = WorkflowRepository(session)
        self.executions = ExecutionService(session)
        self.settings = get_settings()

    async def receive_webhook(
        self,
        *,
        workflow_id: str,
        secret: str,
        payload: dict,
    ) -> WorkflowExecution:
        if not webhook_rate_limiter.allow(
            key=f"{workflow_id}:{secret}",
            limit=self.settings.webhook_rate_limit_per_minute,
        ):
            raise RateLimitError("Webhook rate limit exceeded.")

        workflow = await self.workflows.get(workflow_id)
        if workflow is None or workflow.webhook_secret != secret:
            raise NotFoundError("Webhook not found.")
        if workflow.status != WorkflowStatus.ACTIVE:
            raise ValidationAppError("Workflow is not active.")
        execution = await self.executions.create_execution(
            workflow=workflow,
            payload={"webhook": payload},
            trigger_type=TriggerType.WEBHOOK,
        )
        if not self.settings.enable_background_jobs:
            await self.executions.run_execution(execution=execution)
        return execution
