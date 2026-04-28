from fastapi import APIRouter, Query, status

from app.api.dependencies import CurrentUser, DbSession
from app.core.config import get_settings
from app.schemas.common import Message, Page
from app.schemas.execution import RunWorkflowRequest, WorkflowExecutionRead
from app.schemas.workflow import (
    StepReorderRequest,
    WorkflowCreate,
    WorkflowRead,
    WorkflowStepCreate,
    WorkflowStepRead,
    WorkflowStepUpdate,
    WorkflowUpdate,
)
from app.services.execution_service import ExecutionService
from app.services.workflow_service import WorkflowService, WorkflowStepService
from app.workers.tasks import execute_workflow

router = APIRouter(tags=["Workflows"])


@router.post(
    "/workflows",
    response_model=WorkflowRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_workflow(
    payload: WorkflowCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowRead:
    workflow = await WorkflowService(session).create_workflow(
        user_id=current_user.id,
        data=payload.model_dump(),
    )
    await session.commit()
    await session.refresh(workflow)
    return workflow


@router.get("/workflows", response_model=Page[WorkflowRead])
async def list_workflows(
    current_user: CurrentUser,
    session: DbSession,
    workspace_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Page[WorkflowRead]:
    workflows, total = await WorkflowService(session).list_workflows(
        user_id=current_user.id,
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
    )
    return Page(items=workflows, total=total, limit=limit, offset=offset)


@router.get("/workflows/{workflow_id}", response_model=WorkflowRead)
async def get_workflow(
    workflow_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowRead:
    return await WorkflowService(session).get_workflow(
        workflow_id=workflow_id,
        user_id=current_user.id,
    )


@router.patch("/workflows/{workflow_id}", response_model=WorkflowRead)
async def update_workflow(
    workflow_id: str,
    payload: WorkflowUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowRead:
    workflow = await WorkflowService(session).update_workflow(
        workflow_id=workflow_id,
        user_id=current_user.id,
        data=payload.model_dump(exclude_unset=True),
    )
    await session.commit()
    await session.refresh(workflow)
    return workflow


@router.delete("/workflows/{workflow_id}", response_model=Message)
async def delete_workflow(
    workflow_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> Message:
    await WorkflowService(session).delete_workflow(
        workflow_id=workflow_id,
        user_id=current_user.id,
    )
    await session.commit()
    return Message(message="Workflow archived.")


@router.post("/workflows/{workflow_id}/activate", response_model=WorkflowRead)
async def activate_workflow(
    workflow_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowRead:
    workflow = await WorkflowService(session).activate_workflow(
        workflow_id=workflow_id,
        user_id=current_user.id,
    )
    await session.commit()
    await session.refresh(workflow)
    return workflow


@router.post("/workflows/{workflow_id}/pause", response_model=WorkflowRead)
async def pause_workflow(
    workflow_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowRead:
    workflow = await WorkflowService(session).pause_workflow(
        workflow_id=workflow_id,
        user_id=current_user.id,
    )
    await session.commit()
    await session.refresh(workflow)
    return workflow


@router.post(
    "/workflows/{workflow_id}/steps",
    response_model=WorkflowStepRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_step(
    workflow_id: str,
    payload: WorkflowStepCreate,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowStepRead:
    step = await WorkflowStepService(session).add_step(
        workflow_id=workflow_id,
        user_id=current_user.id,
        data=payload.model_dump(),
    )
    await session.commit()
    await session.refresh(step)
    return step


@router.get("/workflows/{workflow_id}/steps", response_model=list[WorkflowStepRead])
async def list_steps(
    workflow_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> list[WorkflowStepRead]:
    return await WorkflowStepService(session).list_steps(
        workflow_id=workflow_id,
        user_id=current_user.id,
    )


@router.patch("/steps/{step_id}", response_model=WorkflowStepRead)
async def update_step(
    step_id: str,
    payload: WorkflowStepUpdate,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowStepRead:
    step = await WorkflowStepService(session).update_step(
        step_id=step_id,
        user_id=current_user.id,
        data=payload.model_dump(exclude_unset=True),
    )
    await session.commit()
    await session.refresh(step)
    return step


@router.delete("/steps/{step_id}", response_model=Message)
async def delete_step(
    step_id: str,
    current_user: CurrentUser,
    session: DbSession,
) -> Message:
    await WorkflowStepService(session).delete_step(
        step_id=step_id, user_id=current_user.id
    )
    await session.commit()
    return Message(message="Step deleted.")


@router.post(
    "/workflows/{workflow_id}/steps/reorder", response_model=list[WorkflowStepRead]
)
async def reorder_steps(
    workflow_id: str,
    payload: StepReorderRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> list[WorkflowStepRead]:
    steps = await WorkflowStepService(session).reorder_steps(
        workflow_id=workflow_id,
        user_id=current_user.id,
        items=[item.model_dump() for item in payload.items],
    )
    await session.commit()
    return steps


@router.post("/workflows/{workflow_id}/run", response_model=WorkflowExecutionRead)
async def run_workflow(
    workflow_id: str,
    payload: RunWorkflowRequest,
    current_user: CurrentUser,
    session: DbSession,
) -> WorkflowExecutionRead:
    execution = await ExecutionService(session).run_workflow_manually(
        workflow_id=workflow_id,
        user_id=current_user.id,
        payload=payload.payload,
    )
    await session.commit()
    if get_settings().enable_background_jobs:
        execute_workflow.delay(execution.id)
    await session.refresh(execution)
    return execution
