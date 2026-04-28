from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient

from tests.conftest import add_step


async def test_manual_workflow_execution_success_and_logs(
    client: AsyncClient,
    auth_headers: dict[str, str],
    create_workflow: Callable[..., Awaitable[dict[str, Any]]],
) -> None:
    workflow = await create_workflow()
    await add_step(
        client,
        auth_headers,
        workflow["id"],
        step_type="ai_text_classification",
        name="Classify text",
    )
    await add_step(
        client,
        auth_headers,
        workflow["id"],
        step_type="http_request",
        name="Send to CRM",
        config={"mock_response": {"accepted": True}},
    )
    await add_step(
        client,
        auth_headers,
        workflow["id"],
        step_type="create_notification",
        name="Create alert",
    )

    response = await client.post(
        f"/api/v1/workflows/{workflow['id']}/run",
        headers=auth_headers,
        json={"payload": {"text": "Invoice INV-100 total 499.00 due date Friday"}},
    )
    assert response.status_code == 200
    execution = response.json()
    assert execution["status"] == "completed"
    assert (
        execution["output_payload"]["steps"]["Classify text"]["category"] == "invoice"
    )

    logs_response = await client.get(
        f"/api/v1/executions/{execution['id']}/logs",
        headers=auth_headers,
    )
    assert logs_response.status_code == 200
    messages = [log["message"] for log in logs_response.json()]
    assert "workflow started" in messages
    assert "workflow completed" in messages
    assert messages.count("step completed") == 3


async def test_execution_failure_retry_logs_and_retry_endpoint(
    client: AsyncClient,
    auth_headers: dict[str, str],
    create_workflow: Callable[..., Awaitable[dict[str, Any]]],
) -> None:
    workflow = await create_workflow()
    step = await add_step(
        client,
        auth_headers,
        workflow["id"],
        step_type="http_request",
        name="Call unreliable API",
        config={"force_error": True, "error_message": "Vendor timeout"},
        retry_count=1,
    )

    failed_response = await client.post(
        f"/api/v1/workflows/{workflow['id']}/run",
        headers=auth_headers,
        json={"payload": {"text": "hello"}},
    )
    assert failed_response.status_code == 200
    failed_execution = failed_response.json()
    assert failed_execution["status"] == "failed"

    logs_response = await client.get(
        f"/api/v1/executions/{failed_execution['id']}/logs",
        headers=auth_headers,
    )
    messages = [log["message"] for log in logs_response.json()]
    assert "retry attempt scheduled" in messages
    assert messages.count("step failed") == 2

    await client.patch(
        f"/api/v1/steps/{step['id']}",
        headers=auth_headers,
        json={"config": {"mock_response": {"recovered": True}}},
    )
    retry_response = await client.post(
        f"/api/v1/executions/{failed_execution['id']}/retry",
        headers=auth_headers,
    )
    assert retry_response.status_code == 200
    retried = retry_response.json()
    assert retried["retry_of_execution_id"] == failed_execution["id"]
    assert retried["status"] == "completed"
