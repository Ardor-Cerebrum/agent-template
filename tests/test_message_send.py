"""
Tests for A2A message sending endpoints.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_send_message_creates_task(async_client: AsyncClient, sample_message_request: dict):
    """Test that sending a message creates a task."""
    response = await async_client.post("/v1/message:send", json=sample_message_request)

    assert response.status_code == 200

    data = response.json()
    assert "task" in data

    task = data["task"]
    assert "id" in task
    assert "contextId" in task
    assert "status" in task


@pytest.mark.asyncio
async def test_send_message_task_has_valid_id(async_client: AsyncClient, sample_message_request: dict):
    """Test that created task has valid UUID format."""
    response = await async_client.post("/v1/message:send", json=sample_message_request)
    data = response.json()

    task_id = data["task"]["id"]
    context_id = data["task"]["contextId"]

    # Check UUID format (8-4-4-4-12 pattern)
    assert len(task_id) == 36
    assert task_id.count("-") == 4
    assert len(context_id) == 36
    assert context_id.count("-") == 4


@pytest.mark.asyncio
async def test_send_message_initial_status(async_client: AsyncClient, sample_message_request: dict):
    """Test that new task has 'submitted' or valid initial status."""
    response = await async_client.post("/v1/message:send", json=sample_message_request)
    data = response.json()

    status = data["task"]["status"]
    assert "state" in status
    assert status["state"] in ["submitted", "working", "completed"]
    assert "timestamp" in status


@pytest.mark.asyncio
async def test_send_message_includes_history(async_client: AsyncClient, sample_message_request: dict):
    """Test that task includes message in history."""
    response = await async_client.post("/v1/message:send", json=sample_message_request)
    data = response.json()

    history = data["task"].get("history", [])
    assert len(history) >= 1

    # First message should be from user
    user_message = history[0]
    assert user_message["role"] == "user"
    assert user_message["messageId"] == sample_message_request["message"]["messageId"]


@pytest.mark.asyncio
async def test_send_message_with_text_part(async_client: AsyncClient):
    """Test sending message with text part."""
    request = {"message": {"messageId": "text-msg-001", "role": "user", "parts": [{"text": "What is 2 + 2?"}]}}

    response = await async_client.post("/v1/message:send", json=request)
    assert response.status_code == 200

    data = response.json()
    assert data["task"]["history"][0]["parts"][0]["text"] == "What is 2 + 2?"


@pytest.mark.asyncio
async def test_send_message_with_data_part(async_client: AsyncClient):
    """Test sending message with structured data part."""
    request = {
        "message": {
            "messageId": "data-msg-001",
            "role": "user",
            "parts": [{"data": {"action": "calculate", "operands": [10, 20], "operator": "+"}}],
        }
    }

    response = await async_client.post("/v1/message:send", json=request)
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_send_message_with_multiple_parts(async_client: AsyncClient):
    """Test sending message with multiple parts."""
    request = {
        "message": {
            "messageId": "multi-part-msg",
            "role": "user",
            "parts": [{"text": "Here is the data:"}, {"data": {"key": "value"}}],
        }
    }

    response = await async_client.post("/v1/message:send", json=request)
    assert response.status_code == 200

    data = response.json()
    assert len(data["task"]["history"][0]["parts"]) == 2


@pytest.mark.asyncio
async def test_send_message_with_context_id(async_client: AsyncClient, sample_message_with_context: dict):
    """Test sending message with explicit context ID."""
    response = await async_client.post("/v1/message:send", json=sample_message_with_context)

    assert response.status_code == 200

    data = response.json()
    # Context ID should be used or new one created
    assert data["task"]["contextId"] is not None


@pytest.mark.asyncio
async def test_send_message_invalid_role(async_client: AsyncClient):
    """Test that invalid role is rejected."""
    request = {
        "message": {
            "messageId": "invalid-role-msg",
            "role": "invalid",  # Should be 'user' or 'agent'
            "parts": [{"text": "test"}],
        }
    }

    response = await async_client.post("/v1/message:send", json=request)
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_send_message_empty_parts(async_client: AsyncClient):
    """Test that message with empty parts is handled."""
    request = {"message": {"messageId": "empty-parts-msg", "role": "user", "parts": []}}

    response = await async_client.post("/v1/message:send", json=request)
    # Empty parts should still work (agent may respond asking for input)
    assert response.status_code in [200, 422]


@pytest.mark.asyncio
async def test_send_message_missing_message_id(async_client: AsyncClient):
    """Test that missing messageId is rejected."""
    request = {"message": {"role": "user", "parts": [{"text": "test"}]}}

    response = await async_client.post("/v1/message:send", json=request)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_send_message_missing_parts(async_client: AsyncClient):
    """Test that missing parts is rejected."""
    request = {"message": {"messageId": "no-parts-msg", "role": "user"}}

    response = await async_client.post("/v1/message:send", json=request)
    assert response.status_code == 422
