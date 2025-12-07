"""
Google ADK Integration for A2A Protocol.

This module provides integration with Google's Agent Development Kit (ADK)
for automatic conversion of agents to A2A-compatible endpoints.

Usage:
    from app.a2a.adk_integration import create_a2a_app, ADKAgent

    # Create a simple ADK agent
    agent = ADKAgent(
        name="MyAgent",
        description="My AI agent",
        model="gemini-2.0-flash",
    )

    # Convert to A2A-compatible FastAPI app
    a2a_app = create_a2a_app(agent)
"""

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Union

if TYPE_CHECKING:
    from app.a2a.service import A2AService

logger = logging.getLogger(__name__)

# Check if google-adk is available
try:
    from google import adk
    from google.adk import Agent
    from google.adk.tools import FunctionTool

    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False
    logger.warning("google-adk not installed. Install with: pip install google-adk")


def check_adk_available() -> bool:
    """Check if Google ADK is available."""
    return ADK_AVAILABLE


class ADKAgent:
    """
    Wrapper for creating ADK-based agents.

    This class simplifies the creation of Google ADK agents
    that can be exposed via A2A protocol.
    """

    def __init__(
        self,
        name: str,
        description: str,
        model: str = "gemini-2.0-flash",
        instruction: str | None = None,
        tools: list[Callable] | None = None,
    ):
        """
        Initialize an ADK agent.

        Args:
            name: Agent name.
            description: Agent description.
            model: LLM model to use (default: gemini-2.0-flash).
            instruction: System instruction for the agent.
            tools: List of tool functions the agent can use.
        """
        self.name = name
        self.description = description
        self.model = model
        self.instruction = instruction or f"You are {name}. {description}"
        self.tools = tools or []
        self._agent = None

    def build(self) -> "Agent":
        """
        Build the Google ADK Agent instance.

        Returns:
            Configured ADK Agent.

        Raises:
            ImportError: If google-adk is not installed.
        """
        if not ADK_AVAILABLE:
            raise ImportError("google-adk is required for ADK integration. Install with: pip install google-adk")

        # Convert functions to ADK tools
        adk_tools = []
        for tool_func in self.tools:
            adk_tools.append(FunctionTool(tool_func))

        # Create the agent
        self._agent = Agent(
            name=self.name,
            model=self.model,
            instruction=self.instruction,
            tools=adk_tools if adk_tools else None,
        )

        return self._agent

    @property
    def agent(self) -> "Agent":
        """Get the underlying ADK agent, building if necessary."""
        if self._agent is None:
            self.build()
        return self._agent


def create_a2a_app(agent: Union["Agent", ADKAgent]) -> Any:
    """
    Convert an ADK agent to an A2A-compatible FastAPI application.

    This uses Google ADK's built-in A2A support to automatically
    expose the agent via A2A protocol endpoints.

    Args:
        agent: ADK Agent instance or ADKAgent wrapper.

    Returns:
        FastAPI application with A2A endpoints.

    Raises:
        ImportError: If google-adk is not installed.
    """
    if not ADK_AVAILABLE:
        raise ImportError("google-adk is required for A2A conversion. Install with: pip install google-adk")

    # Get the underlying agent if wrapped
    if isinstance(agent, ADKAgent):
        adk_agent = agent.agent
    else:
        adk_agent = agent

    # Use ADK's to_a2a function to create A2A app
    try:
        from google.adk.a2a import to_a2a

        return to_a2a(adk_agent)
    except ImportError:
        logger.warning("google.adk.a2a not available. Using manual A2A implementation.")
        # Fall back to our manual implementation
        return None


def register_adk_agent_with_service(
    agent: Union["Agent", ADKAgent],
    service: "A2AService",
) -> None:
    """
    Register an ADK agent with the A2A service.

    This connects the ADK agent's processing to the A2A service's
    message handling.

    Args:
        agent: ADK Agent instance or ADKAgent wrapper.
        service: A2A service instance.
    """

    # Get the underlying agent if wrapped
    if isinstance(agent, ADKAgent):
        adk_agent = agent.agent
    else:
        adk_agent = agent

    # Override the service's process_message method
    original_process = service.process_message

    async def process_with_adk(message):
        """Process message using ADK agent."""
        try:
            # Extract text from message
            input_text = ""
            for part in message.parts:
                if part.text:
                    input_text += part.text

            # Run through ADK agent
            if ADK_AVAILABLE:
                from google.adk.sessions import InMemorySessionService

                session_service = InMemorySessionService()
                session = session_service.create_session(
                    app_name=adk_agent.name,
                    user_id="a2a-user",
                    session_id=message.context_id or "default",
                )

                # Run agent
                from google.adk.runners import Runner

                runner = Runner(
                    agent=adk_agent,
                    app_name=adk_agent.name,
                    session_service=session_service,
                )

                response_text = ""
                async for event in runner.run_async(
                    user_id="a2a-user",
                    session_id=session.id,
                    new_message=adk.types.Content(
                        role="user",
                        parts=[adk.types.Part(text=input_text)],
                    ),
                ):
                    if hasattr(event, "text") and event.text:
                        response_text += event.text

                return response_text, []
            else:
                # Fall back to original processing
                return await original_process(message)

        except Exception as e:
            logger.error(f"Error processing with ADK: {e}")
            # Fall back to original processing
            return await original_process(message)

    service.process_message = process_with_adk


# =============================================================================
# Example Tool Functions
# =============================================================================


def get_current_time() -> str:
    """Get the current time."""
    from datetime import datetime

    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def calculate(expression: str) -> str:
    """
    Evaluate a simple mathematical expression.

    Args:
        expression: Mathematical expression to evaluate (e.g., "2 + 2")

    Returns:
        The result of the calculation.
    """
    try:
        # Only allow safe operations
        allowed_chars = set("0123456789+-*/().% ")
        if not all(c in allowed_chars for c in expression):
            return "Error: Invalid characters in expression"

        result = eval(expression)
        return str(result)
    except Exception as e:
        return f"Error: {str(e)}"
