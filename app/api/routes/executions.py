from fastapi import APIRouter, Query

from app.api.dependencies import CurrentUser, DbSession
from app.core.config import get_settings
from app.schemas.common import Page
from app.schemas.execution import ExecutionLogRead, WorkflowExecutionRead
from app.services.execution_service import ExecutionService
from app.workers.tasks import execute_workflow

router = APIRouter(prefix="/executions", tags=["Executions"])


@router.get("", response_model=Page[WorkflowExecutionRead])
async def list_executions(
    current_user: CurrentUser,
    session: DbSession,
    workspace_id: str | None = Query(default=None),
    workflow_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Page[WorkflowExecutionRead]:
    executions, total = await ExecutionService(session).list_executions(
        user_id=current_user.id,
        workspace_id=workspace_id,
        workflow_id=workflow_id,
        limit=limit,
        offset=offset,
    )
    return Page(items=executions, total=total, limit=limit, offset=offset)


@router.get("/{execution_id}", response_model=WorkflowExecutionRead)
async def get_execution(
    execution_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowExecutionRead:
    return await ExecutionService(session).get_execution(
        execution_id=execution_id,
        user_id=current_user.id,
    )


@router.get("/{execution_id}/logs", response_model=list[ExecutionLogRead])
async def list_execution_logs(
    execution_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> list[ExecutionLogRead]:
    return await ExecutionService(session).list_logs(
        execution_id=execution_id,
        user_id=current_user.id,
    )


@router.post("/{execution_id}/cancel", response_model=WorkflowExecutionRead)
async def cancel_execution(
    execution_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowExecutionRead:
    execution = await ExecutionService(session).cancel_execution(
        execution_id=execution_id,
        user_id=current_user.id,
    )
    await session.commit()
    await session.refresh(execution)
    return execution


@router.post("/{execution_id}/retry", response_model=WorkflowExecutionRead)
async def retry_execution(
    execution_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowExecutionRead:
    execution = await ExecutionService(session).retry_execution(
        execution_id=execution_id,
        user_id=current_user.id,
    )
    await session.commit()
    if get_settings().enable_background_jobs:
        execute_workflow.delay(execution.id)
    await session.refresh(execution)
    return execution
