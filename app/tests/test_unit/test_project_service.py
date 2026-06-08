from unittest.mock import AsyncMock

import pytest

from app.models.project import Project, ProjectMember, ProjectRole
from app.services.project_service import add_member, create_project
from app.tests.test_unit.conftest import mock_result


class TestProjectService:
    async def test_create_project(self, mock_db):
        mock_db.execute = AsyncMock()
        mock_db.flush = AsyncMock()
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        project = await create_project(mock_db, "Test Project", "desc", "owner-id")
        assert isinstance(project, Project)
        assert project.name == "Test Project"
        assert project.owner_id == "owner-id"

    async def test_add_member(self, mock_db):
        mock_db.execute.return_value = mock_result(None)
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        pm = await add_member(mock_db, "project-id", "user-id", ProjectRole.member)
        assert isinstance(pm, ProjectMember)
        assert pm.role == ProjectRole.member

    async def test_add_duplicate_member_raises(self, mock_db):
        existing = ProjectMember(project_id="p", user_id="u", role=ProjectRole.member)
        mock_db.execute.return_value = mock_result(existing)
        with pytest.raises(ValueError, match="already a member"):
            await add_member(mock_db, "p", "u", ProjectRole.member)
