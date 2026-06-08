from unittest.mock import AsyncMock

from app.models.task import Task, TaskStatus
from app.services.task_service import (
    create_task,
    delete_task,
    get_task_by_id,
)
from app.tests.test_unit.conftest import mock_result


class TestTaskService:
    async def test_create_task(self, mock_db):
        mock_db.commit = AsyncMock()
        mock_db.refresh = AsyncMock()
        t = await create_task(mock_db, "proj-1", "My Task", "desc", TaskStatus.todo, 1, None, None, "user-1")
        assert isinstance(t, Task)
        assert t.title == "My Task"
        assert t.status == TaskStatus.todo

    async def test_get_task_by_id_not_found(self, mock_db):
        mock_db.execute.return_value = mock_result(None)
        result = await get_task_by_id(mock_db, "nonexistent")
        assert result is None

    async def test_delete_task_soft(self, mock_db):
        task = Task(title="To Delete", project_id="p", created_by="u")
        mock_db.execute.return_value = mock_result(task)
        mock_db.commit = AsyncMock()
        await delete_task(mock_db, "task-id")
        assert task.deleted_at is not None
        mock_db.commit.assert_awaited_once()
