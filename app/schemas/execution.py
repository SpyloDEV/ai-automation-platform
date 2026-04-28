from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ExecutionStatus, LogLevel, StepExecutionStatus, TriggerType


class RunWorkflowRequest(BaseModel):
    payload: dict[str, Any] = Field(default_factory=dict)


class WebhookRunResponse(BaseModel):
    execution_id: str
    status: ExecutionStatus


class WorkflowExecutionRead(BaseModel):
    id: str
    workflow_id: str
    workspace_id: str
    triggered_by_user_id: str | None
    trigger_type: TriggerType
    status: ExecutionStatus
    input_payload: dict[str, Any]
    output_payload: dict[str, Any] | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    duration_ms: int | None
    retry_of_execution_id: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StepExecutionRead(BaseModel):
    id: str
    execution_id: str
    step_id: str | None
    status: StepExecutionStatus
    attempt: int
    input_payload: dict[str, Any]
    output_payload: dict[str, Any] | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ExecutionLogRead(BaseModel):
    id: str
    execution_id: str
    step_id: str | None
    level: LogLevel
    message: str
    metadata: dict[str, Any] = Field(validation_alias="log_metadata")
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
