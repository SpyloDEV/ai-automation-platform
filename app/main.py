from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import install_exception_handlers
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        summary="Backend API for AI-powered workflow automation.",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        openapi_tags=[
            {"name": "Authentication", "description": "JWT login and identity."},
            {
                "name": "Workspaces",
                "description": "Workspace and membership management.",
            },
            {"name": "Workflows", "description": "Workflow definitions and steps."},
            {"name": "Executions", "description": "Execution history, logs, retries."},
            {"name": "Webhooks", "description": "Public workflow trigger endpoints."},
            {"name": "Analytics", "description": "Workflow and execution metrics."},
            {"name": "Health", "description": "Service readiness checks."},
        ],
    )
    install_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/health", tags=["Health"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "environment": settings.environment}

    return app


app = create_app()
