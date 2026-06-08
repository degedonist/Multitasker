from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from app.dependencies.permissions import check_project_permission
from app.models.project import Project, ProjectMember, ProjectRole
from app.schemas.auth import TokenData
from app.tests.test_unit.conftest import mock_result


class TestPermissions:
    @pytest.mark.asyncio
    async def test_owner_always_has_access(self):
        mock_db = AsyncMock()
        project = Project(id="p1", name="P", owner_id="owner-id")
        mock_db.execute = AsyncMock(side_effect=[
            mock_result(None),
            mock_result(project),
        ])
        td = TokenData(user_id="owner-id", jti="jti")
        from app.cache import permission_cache
        permission_cache.clear()
        role = await check_project_permission("p1", [ProjectRole.admin], td, mock_db)
        assert role == ProjectRole.owner.value

    @pytest.mark.asyncio
    async def test_member_correct_role(self):
        mock_db = AsyncMock()
        member = ProjectMember(project_id="p1", user_id="member-id", role=ProjectRole.member)
        mock_db.execute = AsyncMock(side_effect=[
            mock_result(member),
            mock_result(None),
        ])
        td = TokenData(user_id="member-id", jti="jti")
        from app.cache import permission_cache
        permission_cache.clear()
        role = await check_project_permission("p1", [ProjectRole.member], td, mock_db)
        assert role == ProjectRole.member.value

    @pytest.mark.asyncio
    async def test_viewer_denied_for_admin(self):
        mock_db = AsyncMock()
        viewer = ProjectMember(project_id="p1", user_id="viewer-id", role=ProjectRole.viewer)
        mock_db.execute = AsyncMock(side_effect=[
            mock_result(viewer),
            mock_result(None),
        ])
        td = TokenData(user_id="viewer-id", jti="jti")
        from app.cache import permission_cache
        permission_cache.clear()
        with pytest.raises(HTTPException) as exc:
            await check_project_permission("p1", [ProjectRole.admin], td, mock_db)
        assert exc.value.status_code == 403

    @pytest.mark.asyncio
    async def test_non_member_forbidden(self):
        mock_db = AsyncMock()
        mock_db.execute = AsyncMock(side_effect=[
            mock_result(None),
            mock_result(None),
        ])
        td = TokenData(user_id="stranger", jti="jti")
        from app.cache import permission_cache
        permission_cache.clear()
        with pytest.raises(HTTPException) as exc:
            await check_project_permission("p1", [ProjectRole.viewer], td, mock_db)
        assert exc.value.status_code == 403

    @pytest.mark.asyncio
    async def test_permission_cache_hit(self):
        mock_db = AsyncMock()
        project = Project(id="p1", name="P", owner_id="owner-id")
        mock_db.execute = AsyncMock(return_value=mock_result(project))
        td = TokenData(user_id="owner-id", jti="jti")
        from app.cache import permission_cache
        permission_cache.clear()
        await check_project_permission("p1", [ProjectRole.owner], td, mock_db)
        from app.cache import get_cached_permission
        cached = get_cached_permission(td.user_id, "p1")
        assert cached == ProjectRole.owner.value
