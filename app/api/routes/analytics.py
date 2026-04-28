from fastapi import APIRouter

from app.api.dependencies import CurrentUser, DbSession
from app.schemas.analytics import (
    ActionUsage,
    AnalyticsOverview,
    FailureSummary,
    WorkflowPerformance,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
async def overview(current_user: CurrentUser, session: DbSession) -> AnalyticsOverview:
    return await AnalyticsService(session).overview(user_id=current_user.id)


@router.get("/workflow-performance", response_model=list[WorkflowPerformance])
async def workflow_performance(
    current_user: CurrentUser,
    session: DbSession,
) -> list[WorkflowPerformance]:
    return await AnalyticsService(session).workflow_performance(user_id=current_user.id)


@router.get("/failures", response_model=list[FailureSummary])
async def failures(
    current_user: CurrentUser,
    session: DbSession,
) -> list[FailureSummary]:
    return await AnalyticsService(session).failures(user_id=current_user.id)


@router.get("/action-usage", response_model=list[ActionUsage])
async def action_usage(
    current_user: CurrentUser, session: DbSession
) -> list[ActionUsage]:
    rows = await AnalyticsService(session).most_used_action_types(
        user_id=current_user.id
    )
    return [ActionUsage(**row) for row in rows]
