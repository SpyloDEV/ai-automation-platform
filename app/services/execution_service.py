from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.engine.executor import WorkflowExecutor
from app.models.enums import ExecutionStatus, TriggerType, WorkflowStatus
from app.models.execution import ExecutionLog, WorkflowExecution
from app.models.workflow import Workflow
from app.repositories.executions import ExecutionLogRepository, ExecutionRepository
from app.repositories.workflows import WorkflowRepository
from app.services.workspace_service import WorkspaceService


class ExecutionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.executions = ExecutionRepository(session)
        self.logs = ExecutionLogRepository(session)
        self.workflows = WorkflowRepository(session)
        self.workspaces = WorkspaceService(session)
        self.settings = get_settings()

    async def create_execution(
        self,
        *,
        workflow: Workflow,
        payload: dict,
        trigger_type: TriggerType,
        triggered_by_user_id: str | None = None,
        retry_of_execution_id: str | None = None,
    ) -> WorkflowExecution:
        execution = await self.executions.create(
            workflow=workflow,
            payload=payload,
            trigger_type=trigger_type,
            triggered_by_user_id=triggered_by_user_id,
            retry_of_execution_id=retry_of_execution_id,
        )
        await self.logs.create(
            execution_id=execution.id,
            message="workflow queued",
            metadata={"trigger_type": trigger_type},
        )
        return execution

    async def run_execution(self, *, execution: WorkflowExecution) -> WorkflowExecution:
        if execution.status == ExecutionStatus.CANCELLED:
            return execution
        await WorkflowExecutor(self.session).execute(execution)
        return execution

    async def run_workflow_manually(
        self,
        *,
        workflow_id: str,
        user_id: str,
        payload: dict,
    ) -> WorkflowExecution:
        workflow = await self.workflows.get_for_user(
            workflow_id=workflow_id, user_id=user_id
        )
        if workflow is None:
            raise NotFoundError("Workflow not found.")
        if workflow.status == WorkflowStatus.ARCHIVED:
            raise PermissionDeniedError("Archived workflows cannot be executed.")
        execution = await self.create_execution(
            workflow=workflow,
            payload=payload,
            trigger_type=TriggerType.MANUAL,
            triggered_by_user_id=user_id,
        )
        if not self.settings.enable_background_jobs:
            await self.run_execution(execution=execution)
        return execution

    async def list_executions(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        workflow_id: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[WorkflowExecution], int]:
        if workspace_id is not None:
            await self.workspaces.ensure_member(
                workspace_id=workspace_id, user_id=user_id
            )
        return await self.executions.list_for_user(
            user_id=user_id,
            workspace_id=workspace_id,
            workflow_id=workflow_id,
            limit=limit,
            offset=offset,
        )

    async def get_execution(
        self, *, execution_id: str, user_id: str
    ) -> WorkflowExecution:
        execution = await self.executions.get_for_user(
            execution_id=execution_id,
            user_id=user_id,
        )
        if execution is None:
            raise NotFoundError("Execution not found.")
        return execution

    async def list_logs(self, *, execution_id: str, user_id: str) -> list[ExecutionLog]:
        execution = await self.get_execution(execution_id=execution_id, user_id=user_id)
        return await self.logs.list_for_execution(execution_id=execution.id)

    async def cancel_execution(
        self, *, execution_id: str, user_id: str
    ) -> WorkflowExecution:
        execution = await self.get_execution(execution_id=execution_id, user_id=user_id)
        if execution.status in {ExecutionStatus.COMPLETED, ExecutionStatus.FAILED}:
            raise PermissionDeniedError("Finished executions cannot be cancelled.")
        execution.status = ExecutionStatus.CANCELLED
        await self.logs.create(execution_id=execution.id, message="workflow cancelled")
        return execution

    async def retry_execution(
        self, *, execution_id: str, user_id: str
    ) -> WorkflowExecution:
        execution = await self.get_execution(execution_id=execution_id, user_id=user_id)
        workflow = await self.workflows.get(execution.workflow_id)
        if workflow is None:
            raise NotFoundError("Workflow not found.")
        retry = await self.create_execution(
            workflow=workflow,
            payload=execution.input_payload,
            trigger_type=execution.trigger_type,
            triggered_by_user_id=user_id,
            retry_of_execution_id=execution.id,
        )
        if not self.settings.enable_background_jobs:
            await self.run_execution(execution=retry)
        return retry
