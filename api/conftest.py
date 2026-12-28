"""Test setup: every test run gets its own temporary database."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
_tmp = tempfile.mkdtemp(prefix="protege-test-")
os.environ["PROTEGE_DATA_DIR"] = _tmp
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp) / 'test.db'}"
os.environ["AI_PROVIDER"] = "mock"
os.environ["PROTEGE_PLAN_LIMITS"] = "off"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture()
def client():
    from sqlmodel import SQLModel

    from db import engine, init_db
    from main import app

    SQLModel.metadata.drop_all(engine)
    init_db()
    with TestClient(app) as c:
        yield c
