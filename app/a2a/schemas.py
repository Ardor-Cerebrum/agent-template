"""
A2A Protocol Pydantic Schemas.

This module defines all the data structures required by the A2A protocol specification.
Based on https://a2a-protocol.org/latest/
"""

from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class TaskState(str, Enum):
    """Possible states of an A2A Task."""

    SUBMITTED = "submitted"
    WORKING = "working"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    INPUT_REQUIRED = "input_required"
    REJECTED = "rejected"
    AUTH_REQUIRED = "auth_required"


# =============================================================================
# Parts - Content containers within Messages and Artifacts
# =============================================================================


class FileWithUri(BaseModel):
    """File reference via URI."""

    uri: str = Field(..., description="URI pointing to the file location")
    media_type: str | None = Field(None, alias="mediaType", description="MIME type of the file")


class FileWithBytes(BaseModel):
    """File content as base64-encoded bytes."""

    bytes: str = Field(..., description="Base64-encoded file content")
    media_type: str | None = Field(None, alias="mediaType", description="MIME type of the file")


class FilePart(BaseModel):
    """File part - can be URI or bytes."""

    file_with_uri: FileWithUri | None = Field(None, alias="fileWithUri")
    file_with_bytes: FileWithBytes | None = Field(None, alias="fileWithBytes")
    name: str | None = Field(None, description="Optional filename")


class TextPart(BaseModel):
    """Text content part."""

    text: str = Field(..., description="Plain text content")


class DataPart(BaseModel):
    """Structured JSON data part."""

    data: dict[str, Any] = Field(..., description="Structured JSON data")


class Part(BaseModel):
    """
    Content container for Messages and Artifacts.

    A Part can contain text, file, or structured data content.
    Only one of the fields should be set.
    """

    text: str | None = Field(None, description="Text content")
    file: FilePart | None = Field(None, description="File content")
    data: dict[str, Any] | None = Field(None, description="Structured JSON data")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")


# =============================================================================
# Messages
# =============================================================================


class Message(BaseModel):
    """
    A single communication turn in A2A protocol.

    Messages represent interactions between users and agents.
    """

    message_id: str = Field(..., alias="messageId", description="Unique message identifier")
    role: Literal["user", "agent"] = Field(..., description="Role of the message sender")
    parts: list[Part] = Field(..., description="Content parts of the message")
    context_id: str | None = Field(None, alias="contextId", description="Context identifier")
    task_id: str | None = Field(None, alias="taskId", description="Associated task identifier")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")
    extensions: list[str] | None = Field(None, description="Extension identifiers")

    model_config = {"populate_by_name": True}


# =============================================================================
# Artifacts
# =============================================================================


class Artifact(BaseModel):
    """
    Tangible output from task processing.

    Artifacts represent the results produced by an agent.
    """

    artifact_id: str = Field(..., alias="artifactId", description="Unique artifact identifier")
    name: str | None = Field(None, description="Artifact name")
    description: str | None = Field(None, description="Artifact description")
    parts: list[Part] = Field(..., description="Content parts of the artifact")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")
    extensions: list[str] | None = Field(None, description="Extension identifiers")

    model_config = {"populate_by_name": True}


# =============================================================================
# Task Status
# =============================================================================


class TaskStatus(BaseModel):
    """Current status of a Task."""

    state: TaskState = Field(..., description="Current task state")
    message: Message | None = Field(None, description="Status message from agent")
    timestamp: datetime | None = Field(None, description="When the status was set")

    model_config = {"populate_by_name": True}


# =============================================================================
# Task
# =============================================================================


class Task(BaseModel):
    """
    Fundamental unit of work in A2A protocol.

    A Task represents an asynchronous unit of work that an agent performs.
    """

    id: str = Field(..., description="Unique task identifier (UUID)")
    context_id: str = Field(..., alias="contextId", description="Context identifier for grouping related tasks")
    status: TaskStatus = Field(..., description="Current task status")
    artifacts: list[Artifact] | None = Field(None, description="Output artifacts")
    history: list[Message] | None = Field(None, description="Interaction history")
    metadata: dict[str, Any] | None = Field(None, description="Custom key/value data")

    model_config = {"populate_by_name": True}


# =============================================================================
# Streaming Events
# =============================================================================


class TaskStatusUpdateEvent(BaseModel):
    """SSE event for task status updates."""

    task_id: str = Field(..., alias="taskId", description="Task identifier")
    context_id: str = Field(..., alias="contextId", description="Context identifier")
    status: TaskStatus = Field(..., description="Updated task status")
    final: bool = Field(..., description="Whether this is the final status update")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")

    model_config = {"populate_by_name": True}


class TaskArtifactUpdateEvent(BaseModel):
    """SSE event for artifact updates."""

    task_id: str = Field(..., alias="taskId", description="Task identifier")
    context_id: str = Field(..., alias="contextId", description="Context identifier")
    artifact: Artifact = Field(..., description="Updated artifact")
    append: bool | None = Field(None, description="Whether to append to existing artifact")
    last_chunk: bool | None = Field(None, alias="lastChunk", description="Whether this is the last chunk")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")

    model_config = {"populate_by_name": True}


# =============================================================================
# Agent Card Components
# =============================================================================


class AgentProvider(BaseModel):
    """Information about the agent's service provider."""

    organization: str = Field(..., description="Organization name")
    url: str | None = Field(None, description="Organization URL")


class AgentSkill(BaseModel):
    """A specific capability or skill of the agent."""

    id: str = Field(..., description="Unique skill identifier")
    name: str = Field(..., description="Human-readable skill name")
    description: str = Field(..., description="Skill description")
    tags: list[str] = Field(default_factory=list, description="Skill tags for categorization")
    examples: list[str] | None = Field(None, description="Example inputs for this skill")
    input_modes: list[str] | None = Field(
        None, alias="inputModes", description="Supported input media types for this skill"
    )
    output_modes: list[str] | None = Field(
        None, alias="outputModes", description="Supported output media types for this skill"
    )

    model_config = {"populate_by_name": True}


class AgentCapabilities(BaseModel):
    """Supported A2A features of the agent."""

    streaming: bool = Field(default=False, description="Supports SSE streaming")
    push_notifications: bool = Field(
        default=False, alias="pushNotifications", description="Supports push notifications"
    )
    state_transition_history: bool = Field(
        default=False, alias="stateTransitionHistory", description="Maintains state transition history"
    )

    model_config = {"populate_by_name": True}


class AgentInterface(BaseModel):
    """Protocol binding interface."""

    type: Literal["jsonrpc", "grpc", "http+json"] = Field(..., description="Interface type")
    url: str | None = Field(None, description="Interface URL")


class SecurityScheme(BaseModel):
    """Security scheme definition for authentication."""

    type: str = Field(..., description="Security scheme type (e.g., 'http', 'apiKey', 'oauth2')")
    scheme: str | None = Field(None, description="HTTP authentication scheme (e.g., 'bearer')")
    bearer_format: str | None = Field(None, alias="bearerFormat", description="Bearer token format hint")
    name: str | None = Field(None, description="API key name for apiKey type")
    in_location: str | None = Field(None, alias="in", description="API key location ('header', 'query', 'cookie')")

    model_config = {"populate_by_name": True}


class AgentCard(BaseModel):
    """
    Agent Card - Digital "business card" for A2A-compliant agents.

    This metadata document describes the agent's capabilities and is
    discoverable at /.well-known/agent-card.json
    """

    protocol_version: str = Field(default="1.0", alias="protocolVersion", description="A2A protocol version")
    name: str = Field(..., description="Human-readable agent name")
    description: str = Field(..., description="Agent purpose description")
    version: str = Field(..., description="Agent version (e.g., '1.0.0')")
    capabilities: AgentCapabilities = Field(..., description="Supported A2A features")
    default_input_modes: list[str] = Field(
        default=["text/plain"], alias="defaultInputModes", description="Supported input media types"
    )
    default_output_modes: list[str] = Field(
        default=["text/plain"], alias="defaultOutputModes", description="Supported output media types"
    )
    skills: list[AgentSkill] = Field(default_factory=list, description="Agent capabilities/skills")
    supported_interfaces: list[AgentInterface] | None = Field(
        None, alias="supportedInterfaces", description="Protocol bindings"
    )
    provider: AgentProvider | None = Field(None, description="Service provider information")
    security_schemes: dict[str, SecurityScheme] | None = Field(
        None, alias="securitySchemes", description="Security scheme definitions"
    )
    security: list[dict[str, list[str]]] | None = Field(None, description="Security requirements")
    supports_extended_agent_card: bool = Field(
        default=False, alias="supportsExtendedAgentCard", description="Extended card support"
    )
    icon_url: str | None = Field(None, alias="iconUrl", description="Agent icon URL")
    documentation_url: str | None = Field(None, alias="documentationUrl", description="Documentation URL")

    model_config = {"populate_by_name": True}


# =============================================================================
# Request/Response Schemas
# =============================================================================


class SendMessageConfiguration(BaseModel):
    """Configuration for sending messages."""

    accepted_output_modes: list[str] | None = Field(
        None, alias="acceptedOutputModes", description="Accepted output media types"
    )
    history_length: int | None = Field(None, alias="historyLength", description="Number of history items to include")
    blocking: bool = Field(default=False, description="Whether to block until task completion")

    model_config = {"populate_by_name": True}


class SendMessageRequest(BaseModel):
    """Request to send a message to the agent."""

    message: Message = Field(..., description="Message to send")
    configuration: SendMessageConfiguration | None = Field(None, description="Request configuration")
    metadata: dict[str, Any] | None = Field(None, description="Additional metadata")


class SendMessageResponse(BaseModel):
    """Response from sending a message."""

    task: Task | None = Field(None, description="Created or updated task")
    message: Message | None = Field(None, description="Response message (for quick responses)")


class GetTaskRequest(BaseModel):
    """Request parameters for getting a task."""

    history_length: int | None = Field(None, alias="historyLength", description="Number of history items to include")

    model_config = {"populate_by_name": True}


class ListTasksRequest(BaseModel):
    """Request parameters for listing tasks."""

    context_id: str | None = Field(None, alias="contextId", description="Filter by context ID")
    status: TaskState | None = Field(None, description="Filter by task status")
    page_size: int = Field(default=50, alias="pageSize", ge=1, le=100, description="Number of items per page")
    page_token: str | None = Field(None, alias="pageToken", description="Pagination token")

    model_config = {"populate_by_name": True}


class ListTasksResponse(BaseModel):
    """Response for listing tasks."""

    tasks: list[Task] = Field(..., description="List of tasks")
    next_page_token: str | None = Field(None, alias="nextPageToken", description="Token for next page")

    model_config = {"populate_by_name": True}


class CancelTaskRequest(BaseModel):
    """Request to cancel a task."""

    reason: str | None = Field(None, description="Reason for cancellation")


class A2AError(BaseModel):
    """A2A protocol error response."""

    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    details: dict[str, Any] | None = Field(None, description="Additional error details")
