from uuid import uuid4


class NotificationActions:
    async def send_email_mock(self, *, config: dict, context: dict) -> dict:
        return {
            "sent": True,
            "to": config.get("to", "ops@example.com"),
            "subject": config.get("subject", "Automation notification"),
            "preview": context.get("previous_step"),
        }

    async def create_notification(self, *, config: dict, context: dict) -> dict:
        return {
            "notification_id": str(uuid4()),
            "title": config.get("title", "Workflow notification"),
            "payload": context.get("previous_step"),
        }
