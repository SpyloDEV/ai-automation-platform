from typing import Any


class HTTPActions:
    async def request(self, *, config: dict, context: dict) -> dict[str, Any]:
        if config.get("force_error"):
            raise RuntimeError(
                config.get("error_message", "Simulated HTTP request failed")
            )

        method = str(config.get("method", "POST")).upper()
        url = str(config.get("url", "https://api.example.test/mock"))
        mock_response = config.get("mock_response")
        if mock_response is None:
            mock_response = {
                "ok": True,
                "echo": config.get("body") or context.get("previous_step"),
            }
        return {
            "method": method,
            "url": url,
            "status_code": int(config.get("mock_status_code", 200)),
            "body": mock_response,
        }
