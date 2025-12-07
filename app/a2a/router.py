"""
A2A Protocol API Router.

This module provides the A2A-compliant API endpoints for agent communication.
"""

import json
import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from app.a2a.agent_card import get_agent_card_json
from app.a2a.schemas import (
    A2AError,
    CancelTaskRequest,
    ListTasksResponse,
    SendMessageRequest,
    SendMessageResponse,
    Task,
    TaskState,
)
from app.a2a.service import A2AService, default_service
from app.core.security import verify_bearer_token

logger = logging.getLogger(__name__)

# Create routers
a2a_router = APIRouter(tags=["A2A Protocol"])
a2a_protected_router = APIRouter(tags=["A2A Protocol"], dependencies=[Depends(verify_bearer_token)])


def get_a2a_service() -> A2AService:
    """
    Dependency to get A2A service instance.

    Override this in your application to provide a custom service with DB session.
    """
    return default_service


# =============================================================================
# Agent Card Endpoints
# =============================================================================


@a2a_router.get(
    "/.well-known/agent-card.json",
    summary="Get Agent Card",
    description="Returns the agent's A2A-compliant metadata card for discovery.",
    response_class=JSONResponse,
)
async def get_agent_card() -> dict[str, Any]:
    """
    Get the Agent Card.

    This endpoint is publicly accessible and returns metadata about the agent,
    including its capabilities, skills, and supported interfaces.
    """
    return get_agent_card_json()


# =============================================================================
# Message Endpoints
# =============================================================================


@a2a_protected_router.post(
    "/v1/message:send",
    summary="Send Message",
    description="Send a message to the agent and receive a task or response.",
    response_model=SendMessageResponse,
)
async def send_message(
    request: SendMessageRequest,
    service: A2AService = Depends(get_a2a_service),
) -> SendMessageResponse:
    """
    Send a message to the agent.

    This creates a new task or adds to an existing conversation context.
    The response includes the task with its current status.
    """
    try:
        return await service.send_message(request)
    except Exception as e:
        logger.error(f"Error processing message: {e}")
        raise HTTPException(
            status_code=500,
            detail=A2AError(
                code="INTERNAL_ERROR",
                message=f"Failed to process message: {str(e)}",
            ).model_dump(),
        ) from e


def json_serialize(obj):
    """JSON serializer with datetime support."""
    if hasattr(obj, "isoformat"):
        return obj.isoformat() + "Z" if obj.tzinfo is None else obj.isoformat()
    raise TypeError(f"Object of type {type(obj).__name__} is not JSON serializable")


@a2a_protected_router.post(
    "/v1/message:stream",
    summary="Stream Message",
    description="Send a message and receive streaming updates via SSE.",
)
async def stream_message(
    request: SendMessageRequest,
    service: A2AService = Depends(get_a2a_service),
):
    """
    Send a message with streaming response.

    Returns Server-Sent Events (SSE) with task status and artifact updates.
    """

    async def event_generator():
        try:
            async for event in service.stream_message(request):
                yield {"data": json.dumps(event, default=json_serialize)}
        except Exception as e:
            logger.error(f"Error in stream: {e}")
            yield {"data": json.dumps({"error": {"code": "STREAM_ERROR", "message": str(e)}})}

    return EventSourceResponse(event_generator())


# =============================================================================
# Task Endpoints
# =============================================================================


@a2a_protected_router.get(
    "/v1/tasks/{task_id}",
    summary="Get Task",
    description="Retrieve a task by its ID.",
    response_model=Task,
)
async def get_task(
    task_id: str,
    history_length: int | None = Query(None, alias="historyLength", ge=0),
    service: A2AService = Depends(get_a2a_service),
) -> Task:
    """
    Get a task by ID.

    Optionally limit the number of history items returned.
    """
    task = await service.get_task(task_id, history_length)
    if not task:
        raise HTTPException(
            status_code=404,
            detail=A2AError(
                code="TASK_NOT_FOUND",
                message=f"Task {task_id} not found",
            ).model_dump(),
        )
    return task


@a2a_protected_router.get(
    "/v1/tasks",
    summary="List Tasks",
    description="List tasks with optional filtering and pagination.",
    response_model=ListTasksResponse,
)
async def list_tasks(
    context_id: str | None = Query(None, alias="contextId"),
    status: TaskState | None = Query(None),
    page_size: int = Query(50, alias="pageSize", ge=1, le=100),
    page_token: str | None = Query(None, alias="pageToken"),
    service: A2AService = Depends(get_a2a_service),
) -> ListTasksResponse:
    """
    List tasks with filtering and pagination.

    - Filter by context ID to get related tasks
    - Filter by status to get tasks in specific states
    - Use pagination for large result sets
    """
    return await service.list_tasks(
        context_id=context_id,
        status=status,
        page_size=page_size,
        page_token=page_token,
    )


@a2a_protected_router.post(
    "/v1/tasks/{task_id}:cancel",
    summary="Cancel Task",
    description="Cancel a running task.",
    response_model=Task,
)
async def cancel_task(
    task_id: str,
    request: CancelTaskRequest | None = None,
    service: A2AService = Depends(get_a2a_service),
) -> Task:
    """
    Cancel a running task.

    Can only cancel tasks that are not in a terminal state.
    """
    reason = request.reason if request else None
    task = await service.cancel_task(task_id, reason)
    if not task:
        raise HTTPException(
            status_code=404,
            detail=A2AError(
                code="TASK_NOT_FOUND",
                message=f"Task {task_id} not found",
            ).model_dump(),
        )
    return task


@a2a_protected_router.post(
    "/v1/tasks/{task_id}:subscribe",
    summary="Subscribe to Task",
    description="Subscribe to task updates via Server-Sent Events.",
)
async def subscribe_to_task(
    task_id: str,
    service: A2AService = Depends(get_a2a_service),
):
    """
    Subscribe to task updates via SSE.

    Receives real-time status and artifact updates for a specific task.
    """

    async def event_generator():
        async for event in service.subscribe_to_task(task_id):
            yield {"data": json.dumps(event, default=json_serialize)}

    return EventSourceResponse(event_generator())
