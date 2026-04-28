from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ExecutionStatus, WorkflowStatus
from app.models.execution import WorkflowExecution
from app.models.workflow import Workflow, WorkflowStep
from app.models.workspace import WorkspaceMember
from app.schemas.analytics import (
    AnalyticsOverview,
    FailureSummary,
    WorkflowPerformance,
)


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def overview(self, *, user_id: str) -> AnalyticsOverview:
        workflow_stats = await self.session.execute(
            select(
                func.count(Workflow.id),
                func.sum(case((Workflow.status == WorkflowStatus.ACTIVE, 1), else_=0)),
            )
            .join(
                WorkspaceMember, WorkspaceMember.workspace_id == Workflow.workspace_id
            )
            .where(WorkspaceMember.user_id == user_id)
        )
        total_workflows, active_workflows = workflow_stats.one()

        execution_stats = await self.session.execute(
            select(
                func.count(WorkflowExecution.id),
                func.sum(
                    case(
                        (WorkflowExecution.status == ExecutionStatus.COMPLETED, 1),
                        else_=0,
                    )
                ),
                func.sum(
                    case(
                        (WorkflowExecution.status == ExecutionStatus.FAILED, 1), else_=0
                    )
                ),
                func.avg(WorkflowExecution.duration_ms),
            )
            .join(
                WorkspaceMember,
                WorkspaceMember.workspace_id == WorkflowExecution.workspace_id,
            )
            .where(WorkspaceMember.user_id == user_id)
        )
        total_executions, completed, failed, avg_duration = execution_stats.one()
        total = int(total_executions or 0)
        success_rate = round((int(completed or 0) / total) * 100, 2) if total else 0.0
        return AnalyticsOverview(
            total_workflows=int(total_workflows or 0),
            active_workflows=int(active_workflows or 0),
            total_executions=total,
            failed_executions=int(failed or 0),
            success_rate=success_rate,
            average_execution_time_ms=(
                round(float(avg_duration), 2) if avg_duration is not None else None
            ),
        )

    async def workflow_performance(self, *, user_id: str) -> list[WorkflowPerformance]:
        result = await self.session.execute(
            select(
                Workflow.id,
                Workflow.name,
                func.count(WorkflowExecution.id),
                func.sum(
                    case(
                        (WorkflowExecution.status == ExecutionStatus.FAILED, 1), else_=0
                    )
                ),
                func.sum(
                    case(
                        (WorkflowExecution.status == ExecutionStatus.COMPLETED, 1),
                        else_=0,
                    )
                ),
                func.avg(WorkflowExecution.duration_ms),
            )
            .join(
                WorkspaceMember, WorkspaceMember.workspace_id == Workflow.workspace_id
            )
            .outerjoin(WorkflowExecution, WorkflowExecution.workflow_id == Workflow.id)
            .where(WorkspaceMember.user_id == user_id)
            .group_by(Workflow.id, Workflow.name)
            .order_by(func.count(WorkflowExecution.id).desc())
        )
        rows = []
        for workflow_id, name, total, failed, completed, avg_duration in result.all():
            total_count = int(total or 0)
            rows.append(
                WorkflowPerformance(
                    workflow_id=workflow_id,
                    workflow_name=name,
                    total_executions=total_count,
                    failed_executions=int(failed or 0),
                    success_rate=(
                        round((int(completed or 0) / total_count) * 100, 2)
                        if total_count
                        else 0.0
                    ),
                    average_duration_ms=(
                        round(float(avg_duration), 2)
                        if avg_duration is not None
                        else None
                    ),
                )
            )
        return rows

    async def failures(self, *, user_id: str) -> list[FailureSummary]:
        performance = await self.workflow_performance(user_id=user_id)
        return [
            FailureSummary(
                workflow_id=row.workflow_id,
                workflow_name=row.workflow_name,
                failed_executions=row.failed_executions,
                failure_rate=(
                    round((row.failed_executions / row.total_executions) * 100, 2)
                    if row.total_executions
                    else 0.0
                ),
            )
            for row in performance
            if row.failed_executions > 0
        ]

    async def most_used_action_types(self, *, user_id: str) -> list[dict]:
        result = await self.session.execute(
            select(WorkflowStep.step_type, func.count(WorkflowStep.id))
            .join(Workflow)
            .join(
                WorkspaceMember, WorkspaceMember.workspace_id == Workflow.workspace_id
            )
            .where(WorkspaceMember.user_id == user_id)
            .group_by(WorkflowStep.step_type)
            .order_by(func.count(WorkflowStep.id).desc())
        )
        return [
            {"action_type": str(row[0]), "count": int(row[1])} for row in result.all()
        ]
