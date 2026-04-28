from pydantic import BaseModel


class AnalyticsOverview(BaseModel):
    total_workflows: int
    active_workflows: int
    total_executions: int
    failed_executions: int
    success_rate: float
    average_execution_time_ms: float | None


class WorkflowPerformance(BaseModel):
    workflow_id: str
    workflow_name: str
    total_executions: int
    failed_executions: int
    success_rate: float
    average_duration_ms: float | None


class FailureSummary(BaseModel):
    workflow_id: str
    workflow_name: str
    failed_executions: int
    failure_rate: float


class ActionUsage(BaseModel):
    action_type: str
    count: int
