import re

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.models.enums import WorkspaceRole
from app.models.workspace import Workspace, WorkspaceMember
from app.repositories.users import UserRepository
from app.repositories.workspaces import WorkspaceRepository

ROLE_RANK = {
    WorkspaceRole.MEMBER: 1,
    WorkspaceRole.ADMIN: 2,
    WorkspaceRole.OWNER: 3,
}


class WorkspaceService:
    def __init__(self, session: AsyncSession) -> None:
        self.workspaces = WorkspaceRepository(session)
        self.users = UserRepository(session)

    async def create_workspace(
        self,
        *,
        user_id: str,
        name: str,
        slug: str | None,
    ) -> Workspace:
        workspace_slug = self._slugify(slug or name)
        if await self.workspaces.get_by_slug(workspace_slug) is not None:
            raise ConflictError("A workspace with this slug already exists.")
        workspace = await self.workspaces.create(name=name, slug=workspace_slug)
        await self.workspaces.add_member(
            workspace_id=workspace.id,
            user_id=user_id,
            role=WorkspaceRole.OWNER,
        )
        return workspace

    async def list_workspaces(self, *, user_id: str) -> list[Workspace]:
        return await self.workspaces.list_for_user(user_id=user_id)

    async def get_workspace(self, *, workspace_id: str, user_id: str) -> Workspace:
        await self.ensure_member(workspace_id=workspace_id, user_id=user_id)
        workspace = await self.workspaces.get(workspace_id)
        if workspace is None:
            raise NotFoundError("Workspace not found.")
        return workspace

    async def update_workspace(
        self,
        *,
        workspace_id: str,
        user_id: str,
        data: dict,
    ) -> Workspace:
        await self.ensure_role(
            workspace_id=workspace_id,
            user_id=user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        workspace = await self.workspaces.get(workspace_id)
        if workspace is None:
            raise NotFoundError("Workspace not found.")
        if data.get("name") is not None:
            workspace.name = data["name"]
        return workspace

    async def invite_member(
        self,
        *,
        workspace_id: str,
        invited_by_user_id: str,
        email: str,
        role: WorkspaceRole,
    ) -> WorkspaceMember:
        await self.ensure_role(
            workspace_id=workspace_id,
            user_id=invited_by_user_id,
            minimum_role=WorkspaceRole.ADMIN,
        )
        user = await self.users.get_by_email(email)
        if user is None:
            raise NotFoundError(
                "Invitee must have an account before joining a workspace."
            )
        existing = await self.workspaces.get_member(
            workspace_id=workspace_id,
            user_id=user.id,
        )
        if existing is not None:
            raise ConflictError("User is already a workspace member.")
        if role == WorkspaceRole.OWNER:
            raise PermissionDeniedError(
                "Only one owner is supported in this demo backend."
            )
        return await self.workspaces.add_member(
            workspace_id=workspace_id,
            user_id=user.id,
            role=role,
        )

    async def ensure_member(
        self, *, workspace_id: str, user_id: str
    ) -> WorkspaceMember:
        member = await self.workspaces.get_member(
            workspace_id=workspace_id, user_id=user_id
        )
        if member is None:
            raise NotFoundError("Workspace not found.")
        return member

    async def ensure_role(
        self,
        *,
        workspace_id: str,
        user_id: str,
        minimum_role: WorkspaceRole,
    ) -> WorkspaceMember:
        member = await self.ensure_member(workspace_id=workspace_id, user_id=user_id)
        if ROLE_RANK[member.role] < ROLE_RANK[minimum_role]:
            raise PermissionDeniedError(
                "You do not have permission for this workspace."
            )
        return member

    def _slugify(self, value: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
        return slug or "workspace"
