from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession


def mock_result(value):
    mock = AsyncMock()
    mock.scalar_one_or_none = MagicMock(return_value=value)
    mock.unique = MagicMock(return_value=mock)
    return mock


@pytest.fixture
def mock_db():
    db = AsyncMock(spec=AsyncSession)
    db.commit = AsyncMock()
    db.flush = AsyncMock()
    db.refresh = AsyncMock()
    db.execute = AsyncMock()
    return db


@pytest.fixture
def mock_execute_none(mock_db):
    mock_db.execute.return_value = mock_result(None)
    return mock_db
