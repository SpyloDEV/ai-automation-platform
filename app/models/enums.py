from enum import StrEnum


def enum_values(enum_cls):
    return [item.value for item in enum_cls]


class WorkspaceRole(StrEnum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"


class WorkflowStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    ARCHIVED = "archived"


class TriggerType(StrEnum):
    WEBHOOK = "webhook"
    SCHEDULE = "schedule"
    MANUAL = "manual"


class ActionType(StrEnum):
    AI_TEXT_CLASSIFICATION = "ai_text_classification"
    AI_DATA_EXTRACTION = "ai_data_extraction"
    HTTP_REQUEST = "http_request"
    DATABASE_WRITE = "database_write"
    SEND_EMAIL_MOCK = "send_email_mock"
    CREATE_NOTIFICATION = "create_notification"
    DELAY = "delay"


class ExecutionStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class StepExecutionStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class LogLevel(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
