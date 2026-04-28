from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ActionType, TriggerType, WorkflowStatus


class WorkflowCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=5000)
    trigger_type: TriggerType = TriggerType.MANUAL


class WorkflowUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=180)
    description: str | None = Field(default=None, max_length=5000)
    trigger_type: TriggerType | None = None
    status: WorkflowStatus | None = None


class WorkflowRead(BaseModel):
    id: str
    workspace_id: str
    name: str
    description: str | None
    status: WorkflowStatus
    trigger_type: TriggerType
    webhook_secret: str
    created_by: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkflowStepCreate(BaseModel):
    step_order: int | None = Field(default=None, ge=1)
    step_type: ActionType
    name: str = Field(min_length=1, max_length=180)
    config: dict[str, Any] = Field(default_factory=dict)
    retry_count: int = Field(default=0, ge=0, le=5)
    timeout_seconds: int = Field(default=30, ge=1, le=300)


class WorkflowStepUpdate(BaseModel):
    step_order: int | None = Field(default=None, ge=1)
    step_type: ActionType | None = None
    name: str | None = Field(default=None, min_length=1, max_length=180)
    config: dict[str, Any] | None = None
    retry_count: int | None = Field(default=None, ge=0, le=5)
    timeout_seconds: int | None = Field(default=None, ge=1, le=300)


class WorkflowStepRead(BaseModel):
    id: str
    workflow_id: str
    step_order: int
    step_type: ActionType
    name: str
    config: dict[str, Any]
    retry_count: int
    timeout_seconds: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StepOrderItem(BaseModel):
    step_id: str
    step_order: int = Field(ge=1)


class StepReorderRequest(BaseModel):
    items: list[StepOrderItem]

    @model_validator(mode="after")
    def ensure_unique_orders(self):
        orders = [item.step_order for item in self.items]
        if len(orders) != len(set(orders)):
            raise ValueError("step_order values must be unique")
        return self
