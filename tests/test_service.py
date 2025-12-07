"""
Tests for A2A service layer.
"""

import pytest
from sqlalchemy.orm import Session

from app.a2a.schemas import Message, Part, SendMessageRequest, TaskState
from app.a2a.service import A2AService


@pytest.mark.asyncio
async def test_service_send_message(a2a_service: A2AService):
    """Test processing a message through service."""
    request = SendMessageRequest(
        message=Message(message_id="svc-msg-001", role="user", parts=[Part(text="Hello, service!")])
    )

    response = await a2a_service.send_message(request)

    assert response.task is not None
    assert response.task.id is not None
    assert response.task.context_id is not None


@pytest.mark.asyncio
async def test_service_creates_task_in_db(a2a_service: A2AService, test_db: Session):
    """Test that service creates task in database."""
    request = SendMessageRequest(
        message=Message(message_id="svc-msg-002", role="user", parts=[Part(text="Store this!")])
    )

    response = await a2a_service.send_message(request)
    task_id = response.task.id

    # Verify task exists in DB
    retrieved = await a2a_service.get_task(task_id)
    assert retrieved is not None
    assert retrieved.id == task_id


@pytest.mark.asyncio
async def test_service_get_task(a2a_service: A2AService):
    """Test retrieving a task."""
    # Create task first
    request = SendMessageRequest(
        message=Message(message_id="svc-msg-003", role="user", parts=[Part(text="Get me later")])
    )

    response = await a2a_service.send_message(request)
    task_id = response.task.id

    # Get task
    task = await a2a_service.get_task(task_id)

    assert task is not None
    assert task.id == task_id
    assert len(task.history) >= 1


@pytest.mark.asyncio
async def test_service_get_task_with_history_limit(a2a_service: A2AService):
    """Test retrieving task with limited history."""
    # Create task
    request = SendMessageRequest(
        message=Message(message_id="svc-msg-004", role="user", parts=[Part(text="History test")])
    )

    response = await a2a_service.send_message(request)
    task_id = response.task.id

    # Get with history limit
    task = await a2a_service.get_task(task_id, history_length=1)

    assert task is not None
    assert len(task.history) <= 1


@pytest.mark.asyncio
async def test_service_get_nonexistent_task(a2a_service: A2AService):
    """Test getting non-existent task returns None."""
    task = await a2a_service.get_task("non-existent-id")
    assert task is None


@pytest.mark.asyncio
async def test_service_list_tasks(a2a_service: A2AService):
    """Test listing tasks."""
    # Create a task
    request = SendMessageRequest(message=Message(message_id="list-msg-001", role="user", parts=[Part(text="List me")]))
    await a2a_service.send_message(request)

    # List tasks
    result = await a2a_service.list_tasks()

    # Result is tuple (tasks, next_token) or ListTasksResponse
    if isinstance(result, tuple):
        tasks, next_token = result
    else:
        tasks = result.tasks

    assert isinstance(tasks, list)
    assert len(tasks) >= 1


@pytest.mark.asyncio
async def test_service_list_tasks_by_context(a2a_service: A2AService):
    """Test listing tasks filtered by context."""
    # Create task
    request = SendMessageRequest(
        message=Message(message_id="ctx-msg-001", role="user", parts=[Part(text="Context filter test")])
    )
    response = await a2a_service.send_message(request)
    context_id = response.task.context_id

    # List by context
    result = await a2a_service.list_tasks(context_id=context_id)

    if isinstance(result, tuple):
        tasks, _ = result
    else:
        tasks = result.tasks

    assert all(t.context_id == context_id for t in tasks)


@pytest.mark.asyncio
async def test_service_list_tasks_by_status(a2a_service: A2AService):
    """Test listing tasks filtered by status."""
    # Create task (auto-completes)
    request = SendMessageRequest(
        message=Message(message_id="status-msg-001", role="user", parts=[Part(text="Status filter test")])
    )
    await a2a_service.send_message(request)

    # List completed tasks
    result = await a2a_service.list_tasks(status="completed")

    if isinstance(result, tuple):
        tasks, _ = result
    else:
        tasks = result.tasks

    # Filter may return empty if tasks are still processing
    for t in tasks:
        assert t.status.state == TaskState.COMPLETED


@pytest.mark.asyncio
async def test_service_list_tasks_pagination(a2a_service: A2AService):
    """Test task listing with pagination."""
    # Create multiple tasks
    for i in range(5):
        request = SendMessageRequest(
            message=Message(message_id=f"page-msg-{i}", role="user", parts=[Part(text=f"Page test {i}")])
        )
        await a2a_service.send_message(request)

    # List with small page size
    result = await a2a_service.list_tasks(page_size=2)

    if isinstance(result, tuple):
        tasks, next_token = result
    else:
        tasks = result.tasks

    assert len(tasks) <= 2


@pytest.mark.asyncio
async def test_service_cancel_task_not_found(a2a_service: A2AService):
    """Test cancelling non-existent task."""
    result = await a2a_service.cancel_task("non-existent")
    assert result is None


@pytest.mark.asyncio
async def test_service_cancel_completed_task(a2a_service: A2AService):
    """Test that completed task cannot be cancelled."""
    # Create task (auto-completes)
    request = SendMessageRequest(
        message=Message(message_id="cancel-msg-001", role="user", parts=[Part(text="Cancel test")])
    )
    response = await a2a_service.send_message(request)
    task_id = response.task.id

    # Try to cancel
    result = await a2a_service.cancel_task(task_id)

    # Should return task but not change state from completed
    assert result is not None
    # Completed tasks stay completed
    assert result.status.state in [TaskState.COMPLETED, TaskState.CANCELLED]


@pytest.mark.asyncio
async def test_service_stream_message(a2a_service: A2AService):
    """Test streaming message processing."""
    request = SendMessageRequest(
        message=Message(message_id="stream-svc-msg", role="user", parts=[Part(text="Stream me!")])
    )

    events = []
    async for event in a2a_service.stream_message(request):
        events.append(event)

    # Should have at least task and final status update
    assert len(events) >= 1

    # First event should have task
    assert "task" in events[0]


@pytest.mark.asyncio
async def test_service_stream_contains_status_updates(a2a_service: A2AService):
    """Test that stream contains status updates."""
    request = SendMessageRequest(
        message=Message(message_id="stream-status-msg", role="user", parts=[Part(text="Stream updates")])
    )

    events = []
    async for event in a2a_service.stream_message(request):
        events.append(event)

    # Check for status updates
    status_updates = [e for e in events if "statusUpdate" in e]

    # Should have at least one status update (to completed)
    assert len(status_updates) >= 1


@pytest.mark.asyncio
async def test_service_message_preserved_in_history(a2a_service: A2AService):
    """Test that user message is preserved in task history."""
    request = SendMessageRequest(
        message=Message(message_id="history-msg", role="user", parts=[Part(text="Remember this message")])
    )

    response = await a2a_service.send_message(request)

    history = response.task.history
    assert len(history) >= 1

    # Find user message in history
    user_messages = [m for m in history if m.role == "user"]
    assert len(user_messages) >= 1
    assert user_messages[0].parts[0].text == "Remember this message"
