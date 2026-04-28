from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient

from tests.conftest import add_step


async def test_analytics_endpoints_include_success_rates_and_failures(
    client: AsyncClient,
    auth_headers: dict[str, str],
    create_workflow: Callable[..., Awaitable[dict[str, Any]]],
) -> None:
    success_workflow = await create_workflow(name="Success flow")
    await add_step(
        client,
        auth_headers,
        success_workflow["id"],
        step_type="ai_text_classification",
        name="Classify text",
    )
    await client.post(
        f"/api/v1/workflows/{success_workflow['id']}/activate",
        headers=auth_headers,
    )
    await client.post(
        f"/api/v1/workflows/{success_workflow['id']}/run",
        headers=auth_headers,
        json={"payload": {"text": "Invoice total 99.00 due date tomorrow"}},
    )

    failed_workflow = await create_workflow(name="Failure flow")
    await add_step(
        client,
        auth_headers,
        failed_workflow["id"],
        step_type="http_request",
        name="Broken API call",
        config={"force_error": True},
    )
    await client.post(
        f"/api/v1/workflows/{failed_workflow['id']}/run",
        headers=auth_headers,
        json={"payload": {}},
    )

    overview_response = await client.get(
        "/api/v1/analytics/overview", headers=auth_headers
    )
    assert overview_response.status_code == 200
    overview = overview_response.json()
    assert overview["total_workflows"] == 2
    assert overview["active_workflows"] == 1
    assert overview["total_executions"] == 2
    assert overview["failed_executions"] == 1
    assert overview["success_rate"] == 50.0

    performance_response = await client.get(
        "/api/v1/analytics/workflow-performance",
        headers=auth_headers,
    )
    assert performance_response.status_code == 200
    assert len(performance_response.json()) == 2

    failures_response = await client.get(
        "/api/v1/analytics/failures", headers=auth_headers
    )
    assert failures_response.status_code == 200
    assert failures_response.json()[0]["workflow_name"] == "Failure flow"

    usage_response = await client.get(
        "/api/v1/analytics/action-usage", headers=auth_headers
    )
    usage = {item["action_type"]: item["count"] for item in usage_response.json()}
    assert usage["ai_text_classification"] == 1
    assert usage["http_request"] == 1
