from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient

from tests.conftest import add_step


async def test_webhook_trigger_validates_secret_and_runs_workflow(
    client: AsyncClient,
    auth_headers: dict[str, str],
    create_workflow: Callable[..., Awaitable[dict[str, Any]]],
) -> None:
    workflow = await create_workflow(trigger_type="webhook")
    await add_step(
        client,
        auth_headers,
        workflow["id"],
        step_type="ai_text_classification",
        name="Classify webhook",
    )
    workflow = (
        await client.post(
            f"/api/v1/workflows/{workflow['id']}/activate",
            headers=auth_headers,
        )
    ).json()

    bad_response = await client.post(
        f"/api/v1/webhooks/{workflow['id']}/wrong-secret",
        json={"text": "Invoice INV-200 total 100.00"},
    )
    assert bad_response.status_code == 404

    response = await client.post(
        f"/api/v1/webhooks/{workflow['id']}/{workflow['webhook_secret']}",
        json={"text": "Invoice INV-200 total 100.00"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["execution_id"]
