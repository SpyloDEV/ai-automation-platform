from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.core.security import generate_secret
from app.models.enums import WorkflowStatus, WorkspaceRole
from app.models.workflow import Workflow, WorkflowStep
from app.repositories.workflows import WorkflowRepository, WorkflowStepRepository
from app.services.workspace_service import WorkspaceService


class WorkflowService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.workflows = WorkflowRepository(session)
        self.steps = WorkflowStepRepository(session)
        self.workspaces = WorkspaceService(session)

    async def create_workflow(self, *, user_id: str, data: dict) -> Workflow:
        await self.workspaces.ensure_role(
            workspace_id=data["workspace_id"],
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        return await self.workflows.create(
            workspace_id=data["workspace_id"],
            name=data["name"],
            description=data.get("description"),
            trigger_type=data["trigger_type"],
            webhook_secret=generate_secret(),
            created_by=user_id,
        )

    async def list_workflows(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Workflow], int]:
        if workspace_id is not None:
            await self.workspaces.ensure_member(
                workspace_id=workspace_id, user_id=user_id
            )
        return await self.workflows.list_for_user(
            user_id=user_id,
            workspace_id=workspace_id,
            limit=limit,
            offset=offset,
        )

    async def get_workflow(self, *, workflow_id: str, user_id: str) -> Workflow:
        workflow = await self.workflows.get_for_user(
            workflow_id=workflow_id, user_id=user_id
        )
        if workflow is None:
            raise NotFoundError("Workflow not found.")
        return workflow

    async def get_public_workflow(self, *, workflow_id: str) -> Workflow:
        workflow = await self.workflows.get(workflow_id)
        if workflow is None:
            raise NotFoundError("Workflow not found.")
        return workflow

    async def update_workflow(
        self,
        *,
        workflow_id: str,
        user_id: str,
        data: dict,
    ) -> Workflow:
        workflow = await self.get_workflow(workflow_id=workflow_id, user_id=user_id)
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        for key, value in data.items():
            setattr(workflow, key, value)
        return workflow

    async def delete_workflow(self, *, workflow_id: str, user_id: str) -> None:
        workflow = await self.get_workflow(workflow_id=workflow_id, user_id=user_id)
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        await self.workflows.delete(workflow)

    async def activate_workflow(self, *, workflow_id: str, user_id: str) -> Workflow:
        workflow = await self.get_workflow(workflow_id=workflow_id, user_id=user_id)
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        steps = await self.steps.list_for_workflow(workflow_id=workflow.id)
        if not steps:
            raise PermissionDeniedError(
                "Workflow needs at least one step before activation."
            )
        workflow.status = WorkflowStatus.ACTIVE
        return workflow

    async def pause_workflow(self, *, workflow_id: str, user_id: str) -> Workflow:
        workflow = await self.get_workflow(workflow_id=workflow_id, user_id=user_id)
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        workflow.status = WorkflowStatus.PAUSED
        return workflow


class WorkflowStepService:
    def __init__(self, session: AsyncSession) -> None:
        self.steps = WorkflowStepRepository(session)
        self.workflows = WorkflowService(session)
        self.workspaces = WorkspaceService(session)

    async def add_step(
        self,
        *,
        workflow_id: str,
        user_id: str,
        data: dict,
    ) -> WorkflowStep:
        workflow = await self.workflows.get_workflow(
            workflow_id=workflow_id, user_id=user_id
        )
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        if data.get("step_order") is None:
            data["step_order"] = await self.steps.next_order(workflow_id=workflow_id)
        return await self.steps.create(workflow_id=workflow_id, data=data)

    async def list_steps(self, *, workflow_id: str, user_id: str) -> list[WorkflowStep]:
        workflow = await self.workflows.get_workflow(
            workflow_id=workflow_id, user_id=user_id
        )
        return await self.steps.list_for_workflow(workflow_id=workflow.id)

    async def update_step(
        self, *, step_id: str, user_id: str, data: dict
    ) -> WorkflowStep:
        step = await self.steps.get_for_user(step_id=step_id, user_id=user_id)
        if step is None:
            raise NotFoundError("Step not found.")
        workflow = await self.workflows.get_workflow(
            workflow_id=step.workflow_id,
            user_id=user_id,
        )
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        for key, value in data.items():
            setattr(step, key, value)
        return step

    async def delete_step(self, *, step_id: str, user_id: str) -> None:
        step = await self.steps.get_for_user(step_id=step_id, user_id=user_id)
        if step is None:
            raise NotFoundError("Step not found.")
        workflow = await self.workflows.get_workflow(
            workflow_id=step.workflow_id,
            user_id=user_id,
        )
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        await self.steps.delete(step)

    async def reorder_steps(
        self,
        *,
        workflow_id: str,
        user_id: str,
        items: list[dict],
    ) -> list[WorkflowStep]:
        workflow = await self.workflows.get_workflow(
            workflow_id=workflow_id, user_id=user_id
        )
        await self.workspaces.ensure_role(
            workspace_id=workflow.workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        steps = {
            step.id: step
            for step in await self.steps.list_for_workflow(workflow_id=workflow_id)
        }
        for item in items:
            step = steps.get(item["step_id"])
            if step is None:
                raise NotFoundError("Step not found.")
            step.step_order = item["step_order"]
        return await self.steps.list_for_workflow(workflow_id=workflow_id)
