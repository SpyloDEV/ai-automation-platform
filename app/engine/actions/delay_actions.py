import asyncio


class DelayActions:
    async def delay(self, *, config: dict, context: dict) -> dict:
        seconds = float(config.get("seconds", 0))
        await asyncio.sleep(min(seconds, 0.05))
        return {
            "delayed_seconds": seconds,
            "previous_step": context.get("previous_step"),
        }
