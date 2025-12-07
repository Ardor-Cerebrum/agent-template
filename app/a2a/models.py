"""
SQLAlchemy models for A2A Task persistence.

This module provides database models for storing A2A tasks and related data.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import JSON, Column, DateTime, String
from sqlalchemy import Enum as SQLEnum

from app.a2a.schemas import TaskState
from app.db.database import Base


class TaskModel(Base):
    """
    SQLAlchemy model for A2A Tasks.

    Stores task state, history, artifacts, and metadata.
    """

    __tablename__ = "a2a_tasks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    context_id = Column(String(36), nullable=False, index=True)

    # Status fields
    state = Column(
        SQLEnum(TaskState, native_enum=False),
        nullable=False,
        default=TaskState.SUBMITTED,
    )
    status_message = Column(JSON, nullable=True)  # Serialized Message
    status_timestamp = Column(DateTime(timezone=True), nullable=True)

    # Content
    artifacts = Column(JSON, nullable=True, default=list)  # List of serialized Artifacts
    history = Column(JSON, nullable=True, default=list)  # List of serialized Messages
    metadata_ = Column("metadata", JSON, nullable=True)  # Custom metadata

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime(timezone=True), onupdate=lambda: datetime.now(UTC))

    def __repr__(self) -> str:
        return f"<TaskModel(id={self.id}, state={self.state})>"

    def to_dict(self) -> dict[str, Any]:
        """Convert model to dictionary for serialization."""
        return {
            "id": self.id,
            "contextId": self.context_id,
            "status": {
                "state": self.state.value if self.state else None,
                "message": self.status_message,
                "timestamp": self.status_timestamp.isoformat() if self.status_timestamp else None,
            },
            "artifacts": self.artifacts or [],
            "history": self.history or [],
            "metadata": self.metadata_,
        }

    @classmethod
    def create_new(
        cls,
        context_id: str,
        state: TaskState = TaskState.SUBMITTED,
        metadata: dict[str, Any] | None = None,
    ) -> "TaskModel":
        """Create a new task with default values."""
        now = datetime.now(UTC)
        return cls(
            id=str(uuid4()),
            context_id=context_id,
            state=state,
            status_timestamp=now,
            created_at=now,
            metadata_=metadata,
            artifacts=[],
            history=[],
        )
