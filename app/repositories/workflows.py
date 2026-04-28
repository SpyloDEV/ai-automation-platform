from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import WorkflowStatus
from app.models.workflow import Workflow, WorkflowStep
from app.models.workspace import WorkspaceMember


class WorkflowRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, workflow_id: str) -> Workflow | None:
        return await self.session.get(Workflow, workflow_id)

    async def get_for_user(self, *, workflow_id: str, user_id: str) -> Workflow | None:
        result = await self.session.execute(
            select(Workflow)
            .join(
                WorkspaceMember, WorkspaceMember.workspace_id == Workflow.workspace_id
            )
            .where(Workflow.id == workflow_id, WorkspaceMember.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        *,
        user_id: str,
        workspace_id: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Workflow], int]:
        filters = [WorkspaceMember.user_id == user_id]
        if workspace_id is not None:
            filters.append(Workflow.workspace_id == workspace_id)

        total = await self.session.scalar(
            select(func.count(Workflow.id))
            .join(
                WorkspaceMember, WorkspaceMember.workspace_id == Workflow.workspace_id
            )
            .where(*filters)
        )
        result = await self.session.execute(
            select(Workflow)
            .join(
                WorkspaceMember, WorkspaceMember.workspace_id == Workflow.workspace_id
            )
            .where(*filters)
            .order_by(Workflow.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def create(
        self,
        *,
        workspace_id: str,
        name: str,
        description: str | None,
        trigger_type,
        webhook_secret: str,
        created_by: str,
    ) -> Workflow:
        workflow = Workflow(
            workspace_id=workspace_id,
            name=name,
            description=description,
            trigger_type=trigger_type,
            webhook_secret=webhook_secret,
            created_by=created_by,
        )
        self.session.add(workflow)
        await self.session.flush()
        return workflow

    async def delete(self, workflow: Workflow) -> None:
        workflow.status = WorkflowStatus.ARCHIVED
        await self.session.flush()


class WorkflowStepRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, step_id: str) -> WorkflowStep | None:
        return await self.session.get(WorkflowStep, step_id)

    async def get_for_user(self, *, step_id: str, user_id: str) -> WorkflowStep | None:
        result = await self.session.execute(
            select(WorkflowStep)
            .join(Workflow)
            .join(
                WorkspaceMember, WorkspaceMember.workspace_id == Workflow.workspace_id
            )
            .where(WorkflowStep.id == step_id, WorkspaceMember.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list_for_workflow(self, *, workflow_id: str) -> list[WorkflowStep]:
        result = await self.session.execute(
            select(WorkflowStep)
            .where(WorkflowStep.workflow_id == workflow_id)
            .order_by(WorkflowStep.step_order.asc())
        )
        return list(result.scalars().all())

    async def next_order(self, *, workflow_id: str) -> int:
        value = await self.session.scalar(
            select(func.max(WorkflowStep.step_order)).where(
                WorkflowStep.workflow_id == workflow_id
            )
        )
        return int(value or 0) + 1

    async def create(self, *, workflow_id: str, data: dict) -> WorkflowStep:
        step = WorkflowStep(workflow_id=workflow_id, **data)
        self.session.add(step)
        await self.session.flush()
        return step

    async def delete(self, step: WorkflowStep) -> None:
        await self.session.delete(step)
        await self.session.flush()
