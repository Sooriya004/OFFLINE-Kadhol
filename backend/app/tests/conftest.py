import os
from pathlib import Path
import tempfile

# Force test environment BEFORE importing app modules
TEST_DB_PATH = Path(tempfile.gettempdir()) / "offline_test_suite.db"
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["JWT_SECRET"] = "test-suite-jwt-secret-key-with-plenty-of-length"
os.environ["GEMINI_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""
os.environ["GOOGLE_MAPS_API_KEY"] = ""

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.database.connection import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_database():
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c
