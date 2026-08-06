import asyncio
import os

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_app.db")
os.environ.setdefault("MLFLOW_ENABLED", "false")

import pytest
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import engine
from app.main import app

TEST_DB_PATH = "test_app.db"


@pytest.fixture(scope="session", autouse=True)
def _prepare_database():
  async def _create_all():
    async with engine.begin() as conn:
      await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()

  asyncio.run(_create_all())

  yield

  if os.path.exists(TEST_DB_PATH):
    os.remove(TEST_DB_PATH)


@pytest.fixture()
def client():
  with TestClient(app) as test_client:
    yield test_client
