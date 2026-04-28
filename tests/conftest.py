import os
from collections.abc import AsyncGenerator, Awaitable, Callable
from typing import Any
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_automation.db")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-ai-automation")
os.environ.setdefault("ENABLE_BACKGROUND_JOBS", "false")
os.environ.setdefault("WEBHOOK_RATE_LIMIT_PER_MINUTE", "1000")

import app.models  # noqa: E402, F401
from app.api import dependencies  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app  # noqa: E402


def _engine_options(database_url: str) -> dict[str, Any]:
    if database_url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}}
    return {"poolclass": NullPool}


test_engine = create_async_engine(
    os.environ["DATABASE_URL"],
    **_engine_options(os.environ["DATABASE_URL"]),
)
TestingSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False)


@pytest.fixture(autouse=True)
async def reset_database() -> AsyncGenerator[None, None]:
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    async def override_get_db() -> AsyncGenerator:
        async with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[dependencies.get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
async def register_user(
    client: AsyncClient,
) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def _register_user(
        email: str = "founder@example.com",
        password: str = "SecurePass123!",
        full_name: str = "Demo Founder",
    ) -> dict[str, Any]:
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "full_name": full_name},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _register_user


@pytest.fixture
async def auth_headers(
    register_user: Callable[..., Awaitable[dict[str, Any]]],
) -> dict[str, str]:
    account = await register_user()
    return {"Authorization": f"Bearer {account['access_token']}"}


@pytest.fixture
async def create_workspace(
    client: AsyncClient,
    auth_headers: dict[str, str],
) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def _create_workspace(name: str = "Automation HQ") -> dict[str, Any]:
        response = await client.post(
            "/api/v1/workspaces",
            headers=auth_headers,
            json={"name": name},
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create_workspace


@pytest.fixture
async def create_workflow(
    client: AsyncClient,
    auth_headers: dict[str, str],
    create_workspace: Callable[..., Awaitable[dict[str, Any]]],
) -> Callable[..., Awaitable[dict[str, Any]]]:
    async def _create_workflow(
        *,
        workspace_id: str | None = None,
        trigger_type: str = "manual",
        name: str = "Inbound AI Workflow",
    ) -> dict[str, Any]:
        if workspace_id is None:
            workspace = await create_workspace(name=f"Automation HQ {uuid4().hex[:8]}")
            workspace_id = workspace["id"]
        response = await client.post(
            "/api/v1/workflows",
            headers=auth_headers,
            json={
                "workspace_id": workspace_id,
                "name": name,
                "description": "Classify payloads and notify the team.",
                "trigger_type": trigger_type,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create_workflow


async def add_step(
    client: AsyncClient,
    headers: dict[str, str],
    workflow_id: str,
    *,
    step_type: str,
    name: str,
    config: dict[str, Any] | None = None,
    retry_count: int = 0,
) -> dict[str, Any]:
    response = await client.post(
        f"/api/v1/workflows/{workflow_id}/steps",
        headers=headers,
        json={
            "step_type": step_type,
            "name": name,
            "config": config or {},
            "retry_count": retry_count,
            "timeout_seconds": 30,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()
