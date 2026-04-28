from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient

from tests.conftest import add_step


async def test_workflow_and_step_crud(
    client: AsyncClient,
    auth_headers: dict[str, str],
    create_workflow: Callable[..., Awaitable[dict[str, Any]]],
) -> None:
    workflow = await create_workflow(trigger_type="webhook")

    classify = await add_step(
        client,
        auth_headers,
        workflow["id"],
        step_type="ai_text_classification",
        name="Classify payload",
    )
    notify = await add_step(
        client,
        auth_headers,
        workflow["id"],
        step_type="create_notification",
        name="Notify ops",
        config={"title": "New workflow event"},
    )

    list_response = await client.get(
        f"/api/v1/workflows/{workflow['id']}/steps",
        headers=auth_headers,
    )
    assert list_response.status_code == 200
    assert [step["name"] for step in list_response.json()] == [
        "Classify payload",
        "Notify ops",
    ]

    update_response = await client.patch(
        f"/api/v1/steps/{classify['id']}",
        headers=auth_headers,
        json={"retry_count": 2},
    )
    assert update_response.status_code == 200
    assert update_response.json()["retry_count"] == 2

    reorder_response = await client.post(
        f"/api/v1/workflows/{workflow['id']}/steps/reorder",
        headers=auth_headers,
        json={
            "items": [
                {"step_id": notify["id"], "step_order": 1},
                {"step_id": classify["id"], "step_order": 2},
            ]
        },
    )
    assert reorder_response.status_code == 200
    assert [step["id"] for step in reorder_response.json()] == [
        notify["id"],
        classify["id"],
    ]

    activate_response = await client.post(
        f"/api/v1/workflows/{workflow['id']}/activate",
        headers=auth_headers,
    )
    assert activate_response.status_code == 200
    assert activate_response.json()["status"] == "active"

    pause_response = await client.post(
        f"/api/v1/workflows/{workflow['id']}/pause",
        headers=auth_headers,
    )
    assert pause_response.status_code == 200
    assert pause_response.json()["status"] == "paused"

    delete_response = await client.delete(
        f"/api/v1/workflows/{workflow['id']}",
        headers=auth_headers,
    )
    assert delete_response.status_code == 200
