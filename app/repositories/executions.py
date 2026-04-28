from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ExecutionStatus, LogLevel, TriggerType
from app.models.execution import ExecutionLog, StepExecution, WorkflowExecution
from app.models.workflow import Workflow
from app.models.workspace import WorkspaceMember


class ExecutionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, execution_id: str) -> WorkflowExecution | None:
        return await self.session.get(WorkflowExecution, execution_id)

    async def get_for_user(
        self,
        *,
        execution_id: str,
        user_id: str,
    ) -> WorkflowExecution | None:
        result = await self.session.execute(
            select(WorkflowExecution)
            .join(
                WorkspaceMember,
                WorkspaceMember.workspace_id == WorkflowExecution.workspace_id,
            )
            .where(
                WorkflowExecution.id == execution_id, WorkspaceMember.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        workflow_id: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[WorkflowExecution], int]:
        filters = [WorkspaceMember.user_id == user_id]
        if workspace_id is not None:
            filters.append(WorkflowExecution.workspace_id == workspace_id)
        if workflow_id is not None:
            filters.append(WorkflowExecution.workflow_id == workflow_id)

        total = await self.session.scalar(
            select(func.count(WorkflowExecution.id))
            .join(
                WorkspaceMember,
                WorkspaceMember.workspace_id == WorkflowExecution.workspace_id,
            )
            .where(*filters)
        )
        result = await self.session.execute(
            select(WorkflowExecution)
            .join(
                WorkspaceMember,
                WorkspaceMember.workspace_id == WorkflowExecution.workspace_id,
            )
            .where(*filters)
            .order_by(WorkflowExecution.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def create(
        self,
        *,
        workflow: Workflow,
        payload: dict,
        trigger_type: TriggerType,
        triggered_by_user_id: str | None = None,
        retry_of_execution_id: str | None = None,
    ) -> WorkflowExecution:
        execution = WorkflowExecution(
            workflow_id=workflow.id,
            workspace_id=workflow.workspace_id,
            triggered_by_user_id=triggered_by_user_id,
            trigger_type=trigger_type,
            input_payload=payload,
            status=ExecutionStatus.QUEUED,
            retry_of_execution_id=retry_of_execution_id,
        )
        self.session.add(execution)
        await self.session.flush()
        return execution


class ExecutionLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_execution(self, *, execution_id: str) -> list[ExecutionLog]:
        result = await self.session.execute(
            select(ExecutionLog)
            .where(ExecutionLog.execution_id == execution_id)
            .order_by(ExecutionLog.created_at.asc())
        )
        return list(result.scalars().all())

    async def create(
        self,
        *,
        execution_id: str,
        message: str,
        level: LogLevel = LogLevel.INFO,
        step_id: str | None = None,
        metadata: dict | None = None,
    ) -> ExecutionLog:
        log = ExecutionLog(
            execution_id=execution_id,
            step_id=step_id,
            level=level,
            message=message,
            log_metadata=metadata or {},
        )
        self.session.add(log)
        await self.session.flush()
        return log


class StepExecutionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, *, data: dict) -> StepExecution:
        step_execution = StepExecution(**data)
        self.session.add(step_execution)
        await self.session.flush()
        return step_execution
