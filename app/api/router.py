from fastapi import APIRouter

from app.api.routes import analytics, auth, executions, webhooks, workflows, workspaces

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(workspaces.router)
api_router.include_router(workflows.router)
api_router.include_router(executions.router)
api_router.include_router(webhooks.router)
api_router.include_router(analytics.router)
