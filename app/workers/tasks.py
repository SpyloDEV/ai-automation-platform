from __future__ import annotations

import asyncio
import logging

from app.db.session import AsyncSessionLocal
from app.repositories.executions import ExecutionRepository
from app.services.execution_service import ExecutionService
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _execute_workflow(execution_id: str) -> dict:
    async with AsyncSessionLocal() as session:
        execution = await ExecutionRepository(session).get(execution_id)
        if execution is None:
            logger.warning(
                "workflow_execution_missing", extra={"execution_id": execution_id}
            )
            return {"status": "missing"}
        await ExecutionService(session).run_execution(execution=execution)
        await session.commit()
        return {"status": str(execution.status), "execution_id": execution.id}


@celery_app.task(name="app.workers.tasks.execute_workflow")
def execute_workflow(execution_id: str) -> dict:
    return asyncio.run(_execute_workflow(execution_id))
