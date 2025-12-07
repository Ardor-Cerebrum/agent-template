"""
A2A Task Service.

This module provides the core business logic for handling A2A tasks,
including task creation, execution, and status management.
"""

import asyncio
import logging
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any, cast
from uuid import uuid4

from sqlalchemy.orm import Session

from app.a2a.models import TaskModel
from app.a2a.schemas import (
    Artifact,
    ListTasksResponse,
    Message,
    Part,
    SendMessageRequest,
    SendMessageResponse,
    Task,
    TaskArtifactUpdateEvent,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
)

logger = logging.getLogger(__name__)


class A2AService:
    """
    Service for handling A2A protocol operations.

    This is the main entry point for implementing agent logic.
    Override the `process_message` method to implement custom agent behavior.
    """

    def __init__(self, db: Session | None = None):
        """
        Initialize the A2A service.

        Args:
            db: Optional database session for task persistence.
        """
        self.db = db
        self._tasks: dict[str, Task] = {}  # In-memory task storage (fallback)

    async def send_message(self, request: SendMessageRequest) -> SendMessageResponse:
        """
        Process a message and return a task or response message.

        Args:
            request: The incoming message request.

        Returns:
            SendMessageResponse: Task or message response.
        """
        # Create a new task or get existing one
        context_id = request.message.context_id or str(uuid4())
        task_id = request.message.task_id or str(uuid4())

        # Create the task
        task = await self._create_task(task_id, context_id, request.message)

        # Process the message asynchronously
        if request.configuration and request.configuration.blocking:
            # Blocking mode - wait for completion
            task = await self._process_and_complete(task, request.message)
        else:
            # Non-blocking mode - start processing in background
            asyncio.create_task(self._process_message_background(task, request.message))

        return SendMessageResponse(task=task, message=None)

    async def stream_message(self, request: SendMessageRequest) -> AsyncGenerator[dict[str, Any]]:
        """
        Process a message with streaming response.

        Args:
            request: The incoming message request.

        Yields:
            Dict containing task, status updates, or artifact updates.
        """
        # Create task
        context_id = request.message.context_id or str(uuid4())
        task_id = request.message.task_id or str(uuid4())
        task = await self._create_task(task_id, context_id, request.message)

        # Yield initial task
        yield {"task": task.model_dump(by_alias=True)}

        # Process and stream updates
        async for event in self._process_message_streaming(task, request.message):
            yield event

    async def get_task(self, task_id: str, history_length: int | None = None) -> Task | None:
        """
        Retrieve a task by ID.

        Args:
            task_id: The task identifier.
            history_length: Optional limit on history items to return.

        Returns:
            Task if found, None otherwise.
        """
        if self.db:
            task_model = self.db.query(TaskModel).filter(TaskModel.id == task_id).first()
            if task_model:
                return self._model_to_task(task_model, history_length)
        else:
            task = self._tasks.get(task_id)
            if task:
                if history_length is not None and task.history:
                    task = task.model_copy()
                    task.history = list(task.history)[-history_length:]
                return task
        return None

    async def list_tasks(
        self,
        context_id: str | None = None,
        status: TaskState | None = None,
        page_size: int = 50,
        page_token: str | None = None,
    ) -> ListTasksResponse:
        """
        List tasks with optional filtering and pagination.

        Args:
            context_id: Optional context ID filter.
            status: Optional status filter.
            page_size: Number of items per page.
            page_token: Pagination token.

        Returns:
            ListTasksResponse with tasks and next page token.
        """
        tasks: list[Task] = []
        next_token: str | None = None

        if self.db:
            query = self.db.query(TaskModel)
            if context_id:
                query = query.filter(TaskModel.context_id == context_id)
            if status:
                query = query.filter(TaskModel.state == status)

            # Pagination
            offset = int(page_token) if page_token else 0
            task_models = query.offset(offset).limit(page_size + 1).all()

            has_more = len(task_models) > page_size
            task_models = task_models[:page_size]
            tasks = [self._model_to_task(m) for m in task_models]

            next_token = str(offset + page_size) if has_more else None
        else:
            # In-memory filtering
            all_tasks = list(self._tasks.values())
            if context_id:
                all_tasks = [t for t in all_tasks if t.context_id == context_id]
            if status:
                all_tasks = [t for t in all_tasks if t.status.state == status]

            offset = int(page_token) if page_token else 0
            tasks = all_tasks[offset : offset + page_size]
            next_token = str(offset + page_size) if len(all_tasks) > offset + page_size else None

        return ListTasksResponse(tasks=tasks, nextPageToken=next_token)

    async def cancel_task(self, task_id: str, reason: str | None = None) -> Task | None:
        """
        Cancel a running task.

        Args:
            task_id: The task identifier.
            reason: Optional cancellation reason.

        Returns:
            Updated task if found, None otherwise.
        """
        task = await self.get_task(task_id)
        if not task:
            return None

        # Only cancel if not in terminal state
        terminal_states = {
            TaskState.COMPLETED,
            TaskState.FAILED,
            TaskState.CANCELLED,
            TaskState.REJECTED,
        }
        if task.status.state in terminal_states:
            return task

        # Update status to cancelled
        now = datetime.now(UTC)
        cancel_message = Message(
            messageId=str(uuid4()),
            role="agent",
            parts=[Part(text=reason or "Task cancelled by user")],
            taskId=task_id,
        )
        task.status = TaskStatus(
            state=TaskState.CANCELLED,
            message=cancel_message,
            timestamp=now,
        )

        # Persist
        await self._save_task(task)

        return task

    async def subscribe_to_task(self, task_id: str) -> AsyncGenerator[dict[str, Any]]:
        """
        Subscribe to task updates via SSE.

        Args:
            task_id: The task identifier.

        Yields:
            Status and artifact update events.
        """
        task = await self.get_task(task_id)
        if not task:
            yield {"error": {"code": "TASK_NOT_FOUND", "message": f"Task {task_id} not found"}}
            return

        # Yield current status
        yield {
            "statusUpdate": TaskStatusUpdateEvent(
                taskId=task_id,
                contextId=task.context_id,
                status=task.status,
                final=task.status.state in {TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED},
            ).model_dump(by_alias=True)
        }

        # For demo: poll for updates (in production, use proper event system)
        last_state = task.status.state
        while task.status.state not in {TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED}:
            await asyncio.sleep(1)
            task = await self.get_task(task_id)
            if task and task.status.state != last_state:
                last_state = task.status.state
                yield {
                    "statusUpdate": TaskStatusUpdateEvent(
                        taskId=task_id,
                        contextId=task.context_id,
                        status=task.status,
                        final=task.status.state in {TaskState.COMPLETED, TaskState.FAILED, TaskState.CANCELLED},
                    ).model_dump(by_alias=True)
                }

    # =========================================================================
    # Override these methods to implement custom agent logic
    # =========================================================================

    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        """
        Process an incoming message and generate a response.

        Override this method to implement custom agent logic.

        Args:
            message: The incoming message.

        Returns:
            Tuple of (response_text, artifacts).
        """
        # Default echo implementation
        input_text = ""
        for part in message.parts:
            if part.text:
                input_text += part.text

        response_text = f"Received your message: {input_text}"
        artifacts = []

        return response_text, artifacts

    # =========================================================================
    # Internal methods
    # =========================================================================

    async def _create_task(self, task_id: str, context_id: str, message: Message) -> Task:
        """Create a new task."""
        now = datetime.now(UTC)
        task = Task(
            id=task_id,
            contextId=context_id,
            status=TaskStatus(state=TaskState.SUBMITTED, timestamp=now),
            history=[message],
            artifacts=[],
        )

        await self._save_task(task)
        return task

    async def _save_task(self, task: Task) -> None:
        """Save task to storage."""
        if self.db:
            task_model = self.db.query(TaskModel).filter(TaskModel.id == task.id).first()
            if task_model:
                # Update existing - use setattr to avoid type issues
                task_model.state = task.status.state
                if task.status.message:
                    task_model.status_message = task.status.message.model_dump(by_alias=True)
                else:
                    task_model.status_message = None
                task_model.status_timestamp = task.status.timestamp
                task_model.artifacts = [a.model_dump(by_alias=True) for a in task.artifacts or []]
                task_model.history = [m.model_dump(by_alias=True) for m in task.history or []]
                task_model.metadata_ = task.metadata
            else:
                # Create new
                task_model = TaskModel(
                    id=task.id,
                    context_id=task.context_id,
                    state=task.status.state,
                    status_message=(task.status.message.model_dump(by_alias=True) if task.status.message else None),
                    status_timestamp=task.status.timestamp,
                    artifacts=[a.model_dump(by_alias=True) for a in (task.artifacts or [])],
                    history=[m.model_dump(by_alias=True) for m in (task.history or [])],
                    metadata_=task.metadata,
                )
                self.db.add(task_model)
            self.db.commit()
        else:
            self._tasks[task.id] = task

    def _model_to_task(self, model: TaskModel, history_length: int | None = None) -> Task:
        """Convert TaskModel to Task schema."""
        # Get history from model
        model_history = cast(list[dict[str, Any]], model.history) if model.history else []
        if history_length is not None:
            model_history = model_history[-history_length:]

        # Parse status message
        status_message: Message | None = None
        model_status_message = cast(dict[str, Any] | None, model.status_message)
        if model_status_message:
            status_message = Message(**model_status_message)

        # Get model values with proper casting
        model_id = cast(str, model.id)
        model_context_id = cast(str, model.context_id)
        model_state = cast(TaskState, model.state)
        model_timestamp = cast(datetime | None, model.status_timestamp)
        model_artifacts = cast(list[dict[str, Any]], model.artifacts) if model.artifacts else []
        model_metadata = cast(dict[str, Any] | None, model.metadata_)

        return Task(
            id=model_id,
            contextId=model_context_id,
            status=TaskStatus(
                state=model_state,
                message=status_message,
                timestamp=model_timestamp,
            ),
            artifacts=[Artifact(**a) for a in model_artifacts],
            history=[Message(**m) for m in model_history],
            metadata=model_metadata,
        )

    async def _process_and_complete(self, task: Task, message: Message) -> Task:
        """Process message and wait for completion."""
        # Update to working state
        task.status = TaskStatus(state=TaskState.WORKING, timestamp=datetime.now(UTC))
        await self._save_task(task)

        try:
            # Process the message
            response_text, artifacts = await self.process_message(message)

            # Create response message
            response_message = Message(
                messageId=str(uuid4()),
                role="agent",
                parts=[Part(text=response_text)],
                taskId=task.id,
                contextId=task.context_id,
            )

            # Update task
            task.status = TaskStatus(
                state=TaskState.COMPLETED,
                message=response_message,
                timestamp=datetime.now(UTC),
            )
            task.artifacts = artifacts
            if task.history:
                task.history.append(response_message)
            else:
                task.history = [response_message]

        except Exception as e:
            logger.error(f"Error processing message: {e}")
            error_message = Message(
                messageId=str(uuid4()),
                role="agent",
                parts=[Part(text=f"Error: {str(e)}")],
                taskId=task.id,
            )
            task.status = TaskStatus(
                state=TaskState.FAILED,
                message=error_message,
                timestamp=datetime.now(UTC),
            )

        await self._save_task(task)
        return task

    async def _process_message_background(self, task: Task, message: Message) -> None:
        """Process message in background."""
        await self._process_and_complete(task, message)

    async def _process_message_streaming(self, task: Task, message: Message) -> AsyncGenerator[dict[str, Any]]:
        """Process message with streaming updates."""
        # Update to working state
        task.status = TaskStatus(state=TaskState.WORKING, timestamp=datetime.now(UTC))
        await self._save_task(task)

        yield {
            "statusUpdate": TaskStatusUpdateEvent(
                taskId=task.id,
                contextId=task.context_id,
                status=task.status,
                final=False,
            ).model_dump(by_alias=True)
        }

        try:
            # Process the message
            response_text, artifacts = await self.process_message(message)

            # Stream artifacts if any
            for i, artifact in enumerate(artifacts):
                yield {
                    "artifactUpdate": TaskArtifactUpdateEvent(
                        taskId=task.id,
                        contextId=task.context_id,
                        artifact=artifact,
                        lastChunk=(i == len(artifacts) - 1),
                    ).model_dump(by_alias=True)
                }
                task.artifacts = (task.artifacts or []) + [artifact]

            # Create response message
            response_message = Message(
                messageId=str(uuid4()),
                role="agent",
                parts=[Part(text=response_text)],
                taskId=task.id,
                contextId=task.context_id,
            )

            # Update task to completed
            task.status = TaskStatus(
                state=TaskState.COMPLETED,
                message=response_message,
                timestamp=datetime.now(UTC),
            )
            if task.history:
                task.history.append(response_message)

        except Exception as e:
            logger.error(f"Error processing message: {e}")
            error_message = Message(
                messageId=str(uuid4()),
                role="agent",
                parts=[Part(text=f"Error: {str(e)}")],
                taskId=task.id,
            )
            task.status = TaskStatus(
                state=TaskState.FAILED,
                message=error_message,
                timestamp=datetime.now(UTC),
            )

        await self._save_task(task)

        # Final status update
        yield {
            "statusUpdate": TaskStatusUpdateEvent(
                taskId=task.id,
                contextId=task.context_id,
                status=task.status,
                final=True,
            ).model_dump(by_alias=True)
        }


# Default service instance (without DB)
default_service = A2AService()
