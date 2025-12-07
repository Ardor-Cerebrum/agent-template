"""
A2A (Agent-to-Agent) Protocol Implementation.

This module provides A2A protocol compliance for the FastAPI application,
enabling seamless communication with other AI agents following the A2A specification.

References:
- https://a2a-protocol.org/latest/
- https://google.github.io/adk-docs/a2a/intro/
"""

from app.a2a.schemas import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
    Artifact,
    Message,
    Part,
    Task,
    TaskState,
    TaskStatus,
)

__all__ = [
    "AgentCard",
    "AgentCapabilities",
    "AgentSkill",
    "Artifact",
    "Message",
    "Part",
    "Task",
    "TaskState",
    "TaskStatus",
]
