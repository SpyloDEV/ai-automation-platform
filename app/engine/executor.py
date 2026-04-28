from copy import deepcopy
from datetime import UTC, datetime
from time import perf_counter

from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.step_runner import StepRunner
from app.models.enums import ExecutionStatus, LogLevel, StepExecutionStatus
from app.repositories.executions import (
    ExecutionLogRepository,
    StepExecutionRepository,
)
from app.repositories.workflows import WorkflowStepRepository


class WorkflowExecutor:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.steps = WorkflowStepRepository(session)
        self.logs = ExecutionLogRepository(session)
        self.step_executions = StepExecutionRepository(session)
        self.runner = StepRunner()

    async def execute(self, execution) -> None:
        started = perf_counter()
        execution.status = ExecutionStatus.RUNNING
        execution.started_at = datetime.now(UTC)
        await self.logs.create(
            execution_id=execution.id,
            message="workflow started",
            metadata={"workflow_id": execution.workflow_id},
        )

        context = {
            "payload": execution.input_payload,
            "previous_step": execution.input_payload,
            "steps": {},
        }
        steps = await self.steps.list_for_workflow(workflow_id=execution.workflow_id)

        try:
            for step in steps:
                await self._run_step(execution=execution, step=step, context=context)
            execution.status = ExecutionStatus.COMPLETED
            execution.output_payload = context
            await self.logs.create(
                execution_id=execution.id, message="workflow completed"
            )
        except Exception as exc:
            execution.status = ExecutionStatus.FAILED
            execution.error_message = str(exc)
            await self.logs.create(
                execution_id=execution.id,
                level=LogLevel.ERROR,
                message="workflow failed",
                metadata={"error": str(exc)},
            )
        finally:
            execution.completed_at = datetime.now(UTC)
            execution.duration_ms = int((perf_counter() - started) * 1000)
            await self.session.flush()

    async def _run_step(self, *, execution, step, context: dict) -> None:
        max_attempts = step.retry_count + 1
        last_error: Exception | None = None
        for attempt in range(1, max_attempts + 1):
            await self.logs.create(
                execution_id=execution.id,
                step_id=step.id,
                message="step started",
                metadata={"step_name": step.name, "attempt": attempt},
            )
            step_execution = await self.step_executions.create(
                data={
                    "execution_id": execution.id,
                    "step_id": step.id,
                    "status": StepExecutionStatus.RUNNING,
                    "attempt": attempt,
                    "input_payload": deepcopy(context),
                    "started_at": datetime.now(UTC),
                }
            )
            try:
                output = await self.runner.run(step=step, context=context)
                step_execution.status = StepExecutionStatus.COMPLETED
                step_execution.output_payload = output
                step_execution.completed_at = datetime.now(UTC)
                context["previous_step"] = output
                context["steps"][step.name] = output
                await self.logs.create(
                    execution_id=execution.id,
                    step_id=step.id,
                    message="step completed",
                    metadata={"step_name": step.name, "attempt": attempt},
                )
                return
            except Exception as exc:
                last_error = exc
                step_execution.status = StepExecutionStatus.FAILED
                step_execution.error_message = str(exc)
                step_execution.completed_at = datetime.now(UTC)
                await self.logs.create(
                    execution_id=execution.id,
                    step_id=step.id,
                    level=LogLevel.ERROR,
                    message="step failed",
                    metadata={
                        "step_name": step.name,
                        "attempt": attempt,
                        "error": str(exc),
                    },
                )
                if attempt < max_attempts:
                    await self.logs.create(
                        execution_id=execution.id,
                        step_id=step.id,
                        level=LogLevel.WARNING,
                        message="retry attempt scheduled",
                        metadata={"next_attempt": attempt + 1},
                    )

        raise RuntimeError(str(last_error) if last_error else "Step failed")
