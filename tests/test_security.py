"""
Tests for A2A authentication and security.
"""

import pytest
from httpx import AsyncClient

from app.core.config import settings


@pytest.mark.asyncio
async def test_agent_card_no_auth_required(async_client: AsyncClient):
    """Test that agent card is publicly accessible without authentication."""
    # Even with security enabled, agent card should be public
    response = await async_client.get("/.well-known/agent-card.json")

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_protected_endpoint_requires_auth(auth_client: AsyncClient):
    """Test that protected endpoints work with valid token."""
    request = {"message": {"messageId": "auth-test-msg", "role": "user", "parts": [{"text": "Test with auth"}]}}

    response = await auth_client.post("/v1/message:send", json=request)

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_missing_auth_returns_401():
    """Test that missing auth token returns 401."""
    from httpx import ASGITransport, AsyncClient

    from main import app

    # Enable security for this test
    original_security = settings.A2A_SECURITY_ENABLED
    original_token = settings.A2A_BEARER_TOKEN
    settings.A2A_SECURITY_ENABLED = True
    settings.A2A_BEARER_TOKEN = "test-token"

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            request = {"message": {"messageId": "no-auth-msg", "role": "user", "parts": [{"text": "Test"}]}}

            response = await client.post("/v1/message:send", json=request)

            assert response.status_code == 401

            data = response.json()
            assert data["detail"]["code"] == "AUTH_REQUIRED"
    finally:
        settings.A2A_SECURITY_ENABLED = original_security
        settings.A2A_BEARER_TOKEN = original_token


@pytest.mark.asyncio
async def test_invalid_token_returns_401():
    """Test that invalid auth token returns 401."""
    from httpx import ASGITransport, AsyncClient

    from main import app

    # Enable security for this test
    original_security = settings.A2A_SECURITY_ENABLED
    original_token = settings.A2A_BEARER_TOKEN
    settings.A2A_SECURITY_ENABLED = True
    settings.A2A_BEARER_TOKEN = "correct-token"

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(
            transport=transport, base_url="http://test", headers={"Authorization": "Bearer wrong-token"}
        ) as client:
            request = {"message": {"messageId": "wrong-token-msg", "role": "user", "parts": [{"text": "Test"}]}}

            response = await client.post("/v1/message:send", json=request)

            assert response.status_code == 401
    finally:
        settings.A2A_SECURITY_ENABLED = original_security
        settings.A2A_BEARER_TOKEN = original_token


@pytest.mark.asyncio
async def test_security_disabled_allows_access():
    """Test that disabled security allows unauthenticated access."""
    from httpx import ASGITransport, AsyncClient

    from main import app

    # Disable security for this test
    original_security = settings.A2A_SECURITY_ENABLED
    settings.A2A_SECURITY_ENABLED = False

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            request = {"message": {"messageId": "no-security-msg", "role": "user", "parts": [{"text": "Test"}]}}

            response = await client.post("/v1/message:send", json=request)

            # Should succeed without auth
            assert response.status_code == 200
    finally:
        settings.A2A_SECURITY_ENABLED = original_security


@pytest.mark.asyncio
async def test_get_tasks_requires_auth():
    """Test that GET /v1/tasks requires authentication when enabled."""
    from httpx import ASGITransport, AsyncClient

    from main import app

    original_security = settings.A2A_SECURITY_ENABLED
    original_token = settings.A2A_BEARER_TOKEN
    settings.A2A_SECURITY_ENABLED = True
    settings.A2A_BEARER_TOKEN = "test-token"

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/v1/tasks")

            assert response.status_code == 401
    finally:
        settings.A2A_SECURITY_ENABLED = original_security
        settings.A2A_BEARER_TOKEN = original_token


@pytest.mark.asyncio
async def test_stream_requires_auth():
    """Test that streaming endpoint requires authentication."""
    from httpx import ASGITransport, AsyncClient

    from main import app

    original_security = settings.A2A_SECURITY_ENABLED
    original_token = settings.A2A_BEARER_TOKEN
    settings.A2A_SECURITY_ENABLED = True
    settings.A2A_BEARER_TOKEN = "test-token"

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            request = {"message": {"messageId": "stream-auth-msg", "role": "user", "parts": [{"text": "Test"}]}}

            response = await client.post("/v1/message:stream", json=request)

            assert response.status_code == 401
    finally:
        settings.A2A_SECURITY_ENABLED = original_security
        settings.A2A_BEARER_TOKEN = original_token
