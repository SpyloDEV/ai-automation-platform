from typing import Any

from app.engine.actions.ai_actions import AIActions
from app.engine.actions.delay_actions import DelayActions
from app.engine.actions.http_actions import HTTPActions
from app.engine.actions.notification_actions import NotificationActions
from app.models.enums import ActionType
from app.models.workflow import WorkflowStep


class StepRunner:
    def __init__(self) -> None:
        self.ai_actions = AIActions()
        self.http_actions = HTTPActions()
        self.notification_actions = NotificationActions()
        self.delay_actions = DelayActions()

    async def run(self, *, step: WorkflowStep, context: dict) -> dict[str, Any]:
        if step.step_type == ActionType.AI_TEXT_CLASSIFICATION:
            return await self.ai_actions.classify(config=step.config, context=context)
        if step.step_type == ActionType.AI_DATA_EXTRACTION:
            return await self.ai_actions.extract(config=step.config, context=context)
        if step.step_type == ActionType.HTTP_REQUEST:
            return await self.http_actions.request(config=step.config, context=context)
        if step.step_type == ActionType.DATABASE_WRITE:
            return {
                "stored": True,
                "record": step.config.get("record") or context.get("previous_step"),
            }
        if step.step_type == ActionType.SEND_EMAIL_MOCK:
            return await self.notification_actions.send_email_mock(
                config=step.config,
                context=context,
            )
        if step.step_type == ActionType.CREATE_NOTIFICATION:
            return await self.notification_actions.create_notification(
                config=step.config,
                context=context,
            )
        if step.step_type == ActionType.DELAY:
            return await self.delay_actions.delay(config=step.config, context=context)
        raise ValueError(f"Unsupported step type: {step.step_type}")
