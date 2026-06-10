import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.engine.analyzer import init_engine

@pytest.fixture(scope="session", autouse=True)
def initialise_engine():
    """Init the Presidio engine once for the entire test session."""
    init_engine()

@pytest.fixture
def client():
    """Test client fixture for integration testing."""
    return TestClient(app)
