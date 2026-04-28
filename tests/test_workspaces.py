from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient


async def test_workspace_permissions_and_member_invite(
    client: AsyncClient,
    auth_headers: dict[str, str],
    create_workspace: Callable[..., Awaitable[dict[str, Any]]],
    register_user: Callable[..., Awaitable[dict[str, Any]]],
) -> None:
    workspace = await create_workspace()
    outsider = await register_user(email="member@example.com")
    outsider_headers = {"Authorization": f"Bearer {outsider['access_token']}"}

    denied_response = await client.get(
        f"/api/v1/workspaces/{workspace['id']}",
        headers=outsider_headers,
    )
    assert denied_response.status_code == 404

    invite_response = await client.post(
        f"/api/v1/workspaces/{workspace['id']}/members",
        headers=auth_headers,
        json={"email": "member@example.com", "role": "member"},
    )
    assert invite_response.status_code == 201
    assert invite_response.json()["role"] == "member"

    member_read_response = await client.get(
        f"/api/v1/workspaces/{workspace['id']}",
        headers=outsider_headers,
    )
    assert member_read_response.status_code == 200

    member_update_response = await client.patch(
        f"/api/v1/workspaces/{workspace['id']}",
        headers=outsider_headers,
        json={"name": "Should Fail"},
    )
    assert member_update_response.status_code == 403
