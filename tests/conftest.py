"""
Pytest configuration and fixtures for A2A tests.
"""

import asyncio
from collections.abc import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.a2a.models import Base as A2ABase
from app.a2a.service import A2AService
from app.core.config import settings
from app.db.database import Base, get_db
from main import app

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop]:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def test_db() -> Generator[Session]:
    """
    Create a fresh database for each test.
    """
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Create all tables
    Base.metadata.create_all(bind=engine)
    A2ABase.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        A2ABase.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(scope="function")
def a2a_service(test_db: Session) -> A2AService:
    """Create A2A service with test database."""
    return A2AService(db=test_db)


@pytest_asyncio.fixture
async def async_client(test_db: Session) -> AsyncGenerator[AsyncClient]:
    """
    Create async HTTP client for testing FastAPI endpoints.
    """

    # Override the database dependency
    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Disable security for tests by default
    original_security = settings.A2A_SECURITY_ENABLED
    settings.A2A_SECURITY_ENABLED = False

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client

    # Restore settings
    settings.A2A_SECURITY_ENABLED = original_security
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_client(test_db: Session) -> AsyncGenerator[AsyncClient]:
    """
    Create async HTTP client with authentication for testing protected endpoints.
    """

    def override_get_db():
        try:
            yield test_db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    # Enable security and set test token
    original_security = settings.A2A_SECURITY_ENABLED
    original_token = settings.A2A_BEARER_TOKEN
    settings.A2A_SECURITY_ENABLED = True
    settings.A2A_BEARER_TOKEN = "test-token-12345"

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", headers={"Authorization": f"Bearer {settings.A2A_BEARER_TOKEN}"}
    ) as client:
        yield client

    # Restore settings
    settings.A2A_SECURITY_ENABLED = original_security
    settings.A2A_BEARER_TOKEN = original_token
    app.dependency_overrides.clear()


@pytest.fixture
def sample_message_request() -> dict:
    """Sample A2A message request."""
    return {"message": {"messageId": "test-msg-001", "role": "user", "parts": [{"text": "Hello, agent!"}]}}


@pytest.fixture
def sample_message_with_context() -> dict:
    """Sample A2A message request with context ID."""
    return {
        "message": {
            "messageId": "test-msg-002",
            "role": "user",
            "parts": [{"text": "Follow-up message"}],
            "contextId": "test-context-001",
        }
    }
