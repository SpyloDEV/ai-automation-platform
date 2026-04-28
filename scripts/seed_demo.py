import asyncio

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.models.enums import ActionType, TriggerType, WorkflowStatus, WorkspaceRole
from app.models.user import User
from app.models.workflow import Workflow, WorkflowStep
from app.models.workspace import Workspace, WorkspaceMember


async def seed() -> None:
    async with AsyncSessionLocal() as session:
        user = User(
            email="demo@example.com",
            full_name="Demo Founder",
            hashed_password=hash_password("DemoPassword123!"),
        )
        workspace = Workspace(name="Demo Automation Co", slug="demo-automation-co")
        session.add_all([user, workspace])
        await session.flush()

        session.add(
            WorkspaceMember(
                workspace_id=workspace.id,
                user_id=user.id,
                role=WorkspaceRole.OWNER,
            )
        )
        workflow = Workflow(
            workspace_id=workspace.id,
            name="Inbound Lead Classifier",
            description="Webhook -> classify text -> mock CRM request -> notification.",
            status=WorkflowStatus.ACTIVE,
            trigger_type=TriggerType.WEBHOOK,
            webhook_secret="whsec_demo_local_seed",
            created_by=user.id,
        )
        session.add(workflow)
        await session.flush()

        session.add_all(
            [
                WorkflowStep(
                    workflow_id=workflow.id,
                    step_order=1,
                    step_type=ActionType.AI_TEXT_CLASSIFICATION,
                    name="Classify inbound text",
                    config={},
                    retry_count=1,
                    timeout_seconds=30,
                ),
                WorkflowStep(
                    workflow_id=workflow.id,
                    step_order=2,
                    step_type=ActionType.HTTP_REQUEST,
                    name="Send to CRM",
                    config={
                        "method": "POST",
                        "url": "https://api.example.test/crm/leads",
                        "mock_response": {
                            "accepted": True,
                            "record_id": "lead_demo_001",
                        },
                    },
                    retry_count=2,
                    timeout_seconds=30,
                ),
                WorkflowStep(
                    workflow_id=workflow.id,
                    step_order=3,
                    step_type=ActionType.CREATE_NOTIFICATION,
                    name="Notify ops",
                    config={"title": "New classified lead"},
                    retry_count=0,
                    timeout_seconds=10,
                ),
            ]
        )
        await session.commit()

    print("Seeded demo@example.com / DemoPassword123!")


if __name__ == "__main__":
    asyncio.run(seed())
