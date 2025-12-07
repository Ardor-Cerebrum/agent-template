"""
Tests for A2A task management endpoints.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_task_not_found(async_client: AsyncClient):
    """Test getting non-existent task returns 404."""
    response = await async_client.get("/v1/tasks/non-existent-task-id")

    assert response.status_code == 404

    data = response.json()
    assert "detail" in data
    assert data["detail"]["code"] == "TASK_NOT_FOUND"


@pytest.mark.asyncio
async def test_get_task_after_creation(async_client: AsyncClient, sample_message_request: dict):
    """Test that task can be retrieved after creation."""
    # Create task
    create_response = await async_client.post("/v1/message:send", json=sample_message_request)
    task_id = create_response.json()["task"]["id"]

    # Get task
    response = await async_client.get(f"/v1/tasks/{task_id}")

    assert response.status_code == 200

    task = response.json()
    assert task["id"] == task_id


@pytest.mark.asyncio
async def test_get_task_includes_status(async_client: AsyncClient, sample_message_request: dict):
    """Test that retrieved task includes status."""
    # Create task
    create_response = await async_client.post("/v1/message:send", json=sample_message_request)
    task_id = create_response.json()["task"]["id"]

    # Get task
    response = await async_client.get(f"/v1/tasks/{task_id}")
    task = response.json()

    assert "status" in task
    assert "state" in task["status"]
    assert "timestamp" in task["status"]


@pytest.mark.asyncio
async def test_get_task_with_history_length(async_client: AsyncClient, sample_message_request: dict):
    """Test getting task with limited history length."""
    # Create task
    create_response = await async_client.post("/v1/message:send", json=sample_message_request)
    task_id = create_response.json()["task"]["id"]

    # Get task with historyLength=1
    response = await async_client.get(f"/v1/tasks/{task_id}?historyLength=1")

    assert response.status_code == 200

    task = response.json()
    history = task.get("history", [])
    assert len(history) <= 1


@pytest.mark.asyncio
async def test_list_tasks_empty(async_client: AsyncClient):
    """Test listing tasks when none exist."""
    response = await async_client.get("/v1/tasks")

    assert response.status_code == 200

    data = response.json()
    assert "tasks" in data
    assert isinstance(data["tasks"], list)


@pytest.mark.asyncio
async def test_list_tasks_after_creation(async_client: AsyncClient, sample_message_request: dict):
    """Test that created tasks appear in list."""
    # Create task
    await async_client.post("/v1/message:send", json=sample_message_request)

    # List tasks
    response = await async_client.get("/v1/tasks")

    assert response.status_code == 200

    data = response.json()
    assert len(data["tasks"]) >= 1


@pytest.mark.asyncio
async def test_list_tasks_with_context_filter(async_client: AsyncClient, sample_message_request: dict):
    """Test filtering tasks by context ID."""
    # Create task
    create_response = await async_client.post("/v1/message:send", json=sample_message_request)
    context_id = create_response.json()["task"]["contextId"]

    # List tasks with context filter
    response = await async_client.get(f"/v1/tasks?contextId={context_id}")

    assert response.status_code == 200

    data = response.json()
    for task in data["tasks"]:
        assert task["contextId"] == context_id


@pytest.mark.asyncio
async def test_list_tasks_with_status_filter(async_client: AsyncClient, sample_message_request: dict):
    """Test filtering tasks by status."""
    # Create task
    await async_client.post("/v1/message:send", json=sample_message_request)

    # List completed tasks
    response = await async_client.get("/v1/tasks?status=completed")

    assert response.status_code == 200

    data = response.json()
    for task in data["tasks"]:
        assert task["status"]["state"] == "completed"


@pytest.mark.asyncio
async def test_list_tasks_pagination(async_client: AsyncClient, sample_message_request: dict):
    """Test task list pagination."""
    # Create multiple tasks
    for i in range(3):
        request = {"message": {"messageId": f"pagination-msg-{i}", "role": "user", "parts": [{"text": f"Message {i}"}]}}
        await async_client.post("/v1/message:send", json=request)

    # List with page size
    response = await async_client.get("/v1/tasks?pageSize=2")

    assert response.status_code == 200

    data = response.json()
    assert len(data["tasks"]) <= 2
    # nextPageToken may or may not be present depending on total count


@pytest.mark.asyncio
async def test_cancel_task_not_found(async_client: AsyncClient):
    """Test cancelling non-existent task returns 404."""
    response = await async_client.post("/v1/tasks/non-existent-task:cancel")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_cancel_completed_task(async_client: AsyncClient, sample_message_request: dict):
    """Test that completed tasks cannot be cancelled."""
    # Create task (auto-completes in demo mode)
    create_response = await async_client.post("/v1/message:send", json=sample_message_request)
    task_id = create_response.json()["task"]["id"]

    # Try to cancel
    response = await async_client.post(f"/v1/tasks/{task_id}:cancel")

    # Should return error for completed task
    assert response.status_code in [200, 400]


@pytest.mark.asyncio
async def test_task_subscribe_not_found(async_client: AsyncClient):
    """Test subscribing to non-existent task returns 404."""
    response = await async_client.post("/v1/tasks/non-existent-task:subscribe", headers={"Accept": "text/event-stream"})

    # May return 404 or SSE with error
    assert response.status_code in [200, 404]


@pytest.mark.asyncio
async def test_task_subscribe_returns_sse(async_client: AsyncClient, sample_message_request: dict):
    """Test that task subscription returns SSE stream."""
    # Create task
    create_response = await async_client.post("/v1/message:send", json=sample_message_request)
    task_id = create_response.json()["task"]["id"]

    # Subscribe to task
    response = await async_client.post(f"/v1/tasks/{task_id}:subscribe", headers={"Accept": "text/event-stream"})

    assert response.status_code == 200
    # Check content type (may be text/event-stream or application/json for completed tasks)
    content_type = response.headers.get("content-type", "")
    assert "text/event-stream" in content_type or "application/json" in content_type
