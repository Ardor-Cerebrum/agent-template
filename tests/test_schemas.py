"""
Tests for A2A schemas and data validation.
"""

import pytest
from pydantic import ValidationError

from app.a2a.schemas import (
    AgentCapabilities,
    AgentCard,
    AgentSkill,
    Artifact,
    Message,
    Part,
    SendMessageRequest,
    Task,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
)


class TestPart:
    """Tests for Part schema."""

    def test_text_part(self):
        """Test creating a text part."""
        part = Part(text="Hello, world!")
        assert part.text == "Hello, world!"
        assert part.file is None
        assert part.data is None

    def test_data_part(self):
        """Test creating a data part."""
        part = Part(data={"key": "value", "number": 42})
        assert part.data == {"key": "value", "number": 42}
        assert part.text is None

    def test_part_with_metadata(self):
        """Test part with metadata."""
        part = Part(text="Hello", metadata={"source": "user"})
        assert part.text == "Hello"
        assert part.metadata == {"source": "user"}


class TestMessage:
    """Tests for Message schema."""

    def test_user_message(self):
        """Test creating a user message."""
        message = Message(message_id="msg-001", role="user", parts=[Part(text="Hello")])
        assert message.message_id == "msg-001"
        assert message.role == "user"
        assert len(message.parts) == 1

    def test_agent_message(self):
        """Test creating an agent message."""
        message = Message(message_id="msg-002", role="agent", parts=[Part(text="Hi there!")])
        assert message.role == "agent"

    def test_invalid_role_rejected(self):
        """Test that invalid role is rejected."""
        with pytest.raises(ValidationError):
            Message(message_id="msg-003", role="invalid", parts=[Part(text="Test")])

    def test_message_with_context(self):
        """Test message with context and task IDs."""
        message = Message(
            message_id="msg-004", role="user", parts=[Part(text="Test")], context_id="ctx-001", task_id="task-001"
        )
        assert message.context_id == "ctx-001"
        assert message.task_id == "task-001"


class TestTaskStatus:
    """Tests for TaskStatus schema."""

    def test_submitted_status(self):
        """Test submitted status."""
        status = TaskStatus(state=TaskState.SUBMITTED)
        assert status.state == TaskState.SUBMITTED
        assert status.message is None

    def test_completed_status_with_message(self):
        """Test completed status with message."""
        response_msg = Message(messageId="resp-001", role="agent", parts=[Part(text="Done!")])
        status = TaskStatus(state=TaskState.COMPLETED, message=response_msg)
        assert status.state == TaskState.COMPLETED
        assert status.message.parts[0].text == "Done!"


class TestTask:
    """Tests for Task schema."""

    def test_minimal_task(self):
        """Test creating minimal task."""
        task = Task(id="task-001", context_id="ctx-001", status=TaskStatus(state=TaskState.SUBMITTED))
        assert task.id == "task-001"
        assert task.context_id == "ctx-001"
        assert task.status.state == TaskState.SUBMITTED

    def test_task_with_history(self):
        """Test task with history."""
        task = Task(
            id="task-002",
            context_id="ctx-002",
            status=TaskStatus(state=TaskState.COMPLETED),
            history=[
                Message(message_id="msg-001", role="user", parts=[Part(text="Hello")]),
                Message(message_id="msg-002", role="agent", parts=[Part(text="Hi!")]),
            ],
        )
        assert len(task.history) == 2
        assert task.history[0].role == "user"
        assert task.history[1].role == "agent"

    def test_task_with_artifacts(self):
        """Test task with artifacts."""
        task = Task(
            id="task-003",
            context_id="ctx-003",
            status=TaskStatus(state=TaskState.COMPLETED),
            artifacts=[Artifact(artifact_id="art-001", name="result", parts=[Part(data={"result": 42})])],
        )
        assert len(task.artifacts) == 1
        assert task.artifacts[0].name == "result"


class TestArtifact:
    """Tests for Artifact schema."""

    def test_minimal_artifact(self):
        """Test creating minimal artifact."""
        artifact = Artifact(artifact_id="art-001", parts=[Part(text="Output text")])
        assert artifact.artifact_id == "art-001"
        assert len(artifact.parts) == 1

    def test_artifact_with_description(self):
        """Test artifact with description."""
        artifact = Artifact(
            artifact_id="art-002",
            name="calculation_result",
            description="Result of the calculation",
            parts=[Part(data={"value": 100})],
        )
        assert artifact.name == "calculation_result"
        assert artifact.description == "Result of the calculation"


class TestSendMessageRequest:
    """Tests for SendMessageRequest schema."""

    def test_minimal_request(self):
        """Test creating minimal request."""
        request = SendMessageRequest(message=Message(message_id="msg-001", role="user", parts=[Part(text="Hello")]))
        assert request.message.message_id == "msg-001"
        assert request.configuration is None

    def test_request_with_configuration(self):
        """Test request with configuration."""
        from app.a2a.schemas import SendMessageConfiguration

        request = SendMessageRequest(
            message=Message(message_id="msg-002", role="user", parts=[Part(text="Hello")]),
            configuration=SendMessageConfiguration(blocking=True, history_length=10),
        )
        assert request.configuration.blocking is True
        assert request.configuration.history_length == 10


class TestAgentCard:
    """Tests for AgentCard schema."""

    def test_minimal_agent_card(self):
        """Test creating minimal agent card."""
        card = AgentCard(
            protocol_version="1.0",
            name="Test Agent",
            description="A test agent",
            version="1.0.0",
            capabilities=AgentCapabilities(streaming=True),
            default_input_modes=["text/plain"],
            default_output_modes=["text/plain"],
            skills=[AgentSkill(id="test", name="Test Skill", description="A test skill", tags=["test"])],
        )
        assert card.name == "Test Agent"
        assert card.protocol_version == "1.0"
        assert card.capabilities.streaming is True

    def test_agent_card_serialization(self):
        """Test that agent card serializes correctly."""
        card = AgentCard(
            protocolVersion="1.0",
            name="Test Agent",
            description="A test agent",
            version="1.0.0",
            capabilities=AgentCapabilities(streaming=True, pushNotifications=False, stateTransitionHistory=True),
            defaultInputModes=["text/plain"],
            defaultOutputModes=["text/plain", "application/json"],
            skills=[AgentSkill(id="skill1", name="Skill One", description="First skill", tags=["general"])],
        )

        # Should serialize to dict without errors
        data = card.model_dump(by_alias=True, exclude_none=True)

        assert data["protocolVersion"] == "1.0"
        assert "capabilities" in data
        assert "skills" in data


class TestTaskStatusUpdateEvent:
    """Tests for streaming event schemas."""

    def test_status_update_event(self):
        """Test creating status update event."""
        event = TaskStatusUpdateEvent(
            task_id="task-001", context_id="ctx-001", status=TaskStatus(state=TaskState.WORKING), final=False
        )
        assert event.task_id == "task-001"
        assert event.final is False

    def test_final_status_update(self):
        """Test final status update."""
        event = TaskStatusUpdateEvent(
            task_id="task-002", context_id="ctx-002", status=TaskStatus(state=TaskState.COMPLETED), final=True
        )
        assert event.final is True
        assert event.status.state == TaskState.COMPLETED
