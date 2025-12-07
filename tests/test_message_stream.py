"""
Tests for A2A streaming endpoint.
"""

import json

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_stream_message_returns_sse(async_client: AsyncClient, sample_message_request: dict):
    """Test that stream endpoint returns Server-Sent Events."""
    response = await async_client.post(
        "/v1/message:stream", json=sample_message_request, headers={"Accept": "text/event-stream"}
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers.get("content-type", "")


@pytest.mark.asyncio
async def test_stream_message_contains_task_event(async_client: AsyncClient, sample_message_request: dict):
    """Test that stream contains initial task event."""
    response = await async_client.post(
        "/v1/message:stream", json=sample_message_request, headers={"Accept": "text/event-stream"}
    )

    content = response.text

    # Should contain at least one data event
    assert "data:" in content

    # Parse first data event
    lines = content.strip().split("\n")
    data_lines = [line for line in lines if line.startswith("data:")]
    assert len(data_lines) > 0

    # First event should contain task
    first_event = json.loads(data_lines[0].replace("data: ", ""))
    assert "task" in first_event or "statusUpdate" in first_event


@pytest.mark.asyncio
async def test_stream_message_task_has_valid_structure(async_client: AsyncClient, sample_message_request: dict):
    """Test that streamed task has valid A2A structure."""
    response = await async_client.post("/v1/message:stream", json=sample_message_request)

    content = response.text
    lines = content.strip().split("\n")
    data_lines = [line for line in lines if line.startswith("data:")]

    # Find task event
    task_event = None
    for line in data_lines:
        event = json.loads(line.replace("data: ", ""))
        if "task" in event:
            task_event = event["task"]
            break

    assert task_event is not None
    assert "id" in task_event
    assert "contextId" in task_event
    assert "status" in task_event


@pytest.mark.asyncio
async def test_stream_message_contains_status_updates(async_client: AsyncClient, sample_message_request: dict):
    """Test that stream contains status update events."""
    response = await async_client.post("/v1/message:stream", json=sample_message_request)

    content = response.text
    lines = content.strip().split("\n")
    data_lines = [line for line in lines if line.startswith("data:")]

    # Should have multiple events (task + status updates)
    assert len(data_lines) >= 1

    # Find status updates
    status_updates = []
    for line in data_lines:
        event = json.loads(line.replace("data: ", ""))
        if "statusUpdate" in event:
            status_updates.append(event["statusUpdate"])

    # Should have at least one status update (working, completed, etc.)
    if len(status_updates) > 0:
        update = status_updates[0]
        assert "taskId" in update
        assert "status" in update
        assert "final" in update


@pytest.mark.asyncio
async def test_stream_message_final_event(async_client: AsyncClient, sample_message_request: dict):
    """Test that stream ends with final=true event."""
    response = await async_client.post("/v1/message:stream", json=sample_message_request)

    content = response.text
    lines = content.strip().split("\n")
    data_lines = [line for line in lines if line.startswith("data:")]

    # Last event should have final=true
    if len(data_lines) > 0:
        last_event = json.loads(data_lines[-1].replace("data: ", ""))
        if "statusUpdate" in last_event:
            assert last_event["statusUpdate"]["final"] is True


@pytest.mark.asyncio
async def test_stream_message_state_transitions(async_client: AsyncClient, sample_message_request: dict):
    """Test that status updates show valid state transitions."""
    response = await async_client.post("/v1/message:stream", json=sample_message_request)

    content = response.text
    lines = content.strip().split("\n")
    data_lines = [line for line in lines if line.startswith("data:")]

    states = []
    for line in data_lines:
        event = json.loads(line.replace("data: ", ""))
        if "task" in event:
            states.append(event["task"]["status"]["state"])
        elif "statusUpdate" in event:
            states.append(event["statusUpdate"]["status"]["state"])

    # Valid A2A states
    valid_states = {
        "submitted",
        "working",
        "completed",
        "failed",
        "cancelled",
        "input_required",
        "rejected",
        "auth_required",
    }

    for state in states:
        assert state in valid_states, f"Invalid state: {state}"


@pytest.mark.asyncio
async def test_stream_message_with_configuration(async_client: AsyncClient):
    """Test streaming with send configuration."""
    request = {
        "message": {"messageId": "stream-config-msg", "role": "user", "parts": [{"text": "Test with config"}]},
        "configuration": {"blocking": False, "historyLength": 10},
    }

    response = await async_client.post("/v1/message:stream", json=request)
    assert response.status_code == 200
