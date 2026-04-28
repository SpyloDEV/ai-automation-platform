from typing import Any

from app.services.ai_service import MockAIService


class AIActions:
    def __init__(self) -> None:
        self.ai = MockAIService()

    async def classify(self, *, config: dict, context: dict) -> dict[str, Any]:
        payload = context.get("payload", {})
        text = (
            config.get("text")
            or payload.get("text")
            or payload.get("webhook", {}).get("text")
            or ""
        )
        return self.ai.classify_text(str(text))

    async def extract(self, *, config: dict, context: dict) -> dict[str, Any]:
        payload = context.get("payload", {})
        text = (
            config.get("text")
            or payload.get("text")
            or payload.get("webhook", {}).get("text")
            or ""
        )
        return self.ai.extract_fields(str(text))
