"""
Example A2A Agent Implementation.

This module provides an example of how to create a custom A2A agent
by extending the A2AService class.

Usage:
    from app.a2a.examples.echo_agent import EchoAgentService

    # Use as the A2A service
    service = EchoAgentService()
"""

import logging
from datetime import datetime
from uuid import uuid4

from app.a2a.schemas import Artifact, Message, Part
from app.a2a.service import A2AService

logger = logging.getLogger(__name__)


class EchoAgentService(A2AService):
    """
    Example A2A agent that echoes messages back.

    This is a simple demonstration of how to implement a custom agent
    by overriding the process_message method.
    """

    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        """
        Process an incoming message and generate an echo response.

        Args:
            message: The incoming message.

        Returns:
            Tuple of (response_text, artifacts).
        """
        # Extract text from message parts
        input_text = ""
        for part in message.parts:
            if part.text:
                input_text += part.text

        # Create echo response
        response_text = f"🔊 Echo: {input_text}"

        # Add timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        response_text += f"\n\n📅 Received at: {timestamp}"

        # No artifacts for echo agent
        artifacts = []

        return response_text, artifacts


class CalculatorAgentService(A2AService):
    """
    Example A2A agent that performs calculations.

    Demonstrates a more complex agent with artifact generation.
    """

    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        """
        Process a calculation request.

        Args:
            message: The incoming message containing a math expression.

        Returns:
            Tuple of (response_text, artifacts).
        """
        # Extract text from message parts
        input_text = ""
        for part in message.parts:
            if part.text:
                input_text += part.text

        # Try to evaluate as a mathematical expression
        try:
            # Only allow safe operations
            allowed_chars = set("0123456789+-*/().% ")
            expression = input_text.strip()

            if not expression:
                return "Please provide a mathematical expression to calculate.", []

            if not all(c in allowed_chars for c in expression):
                return (
                    f"Invalid expression. Only basic math operations are allowed.\nReceived: {expression}",
                    [],
                )

            result = eval(expression)
            response_text = f"🧮 {expression} = {result}"

            # Create an artifact with the calculation details
            artifact = Artifact(
                artifact_id=str(uuid4()),
                name="calculation_result",
                description="Result of mathematical calculation",
                parts=[
                    Part(
                        data={
                            "expression": expression,
                            "result": result,
                            "type": type(result).__name__,
                        }
                    )
                ],
            )

            return response_text, [artifact]

        except ZeroDivisionError:
            return "❌ Error: Division by zero is not allowed.", []
        except Exception as e:
            logger.error(f"Calculation error: {e}")
            return f"❌ Error evaluating expression: {str(e)}", []


class MultiSkillAgentService(A2AService):
    """
    Example A2A agent with multiple skills.

    Demonstrates how to route requests to different handlers based on content.
    """

    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        """
        Process a message and route to appropriate skill handler.

        Args:
            message: The incoming message.

        Returns:
            Tuple of (response_text, artifacts).
        """
        # Extract text from message parts
        input_text = ""
        for part in message.parts:
            if part.text:
                input_text += part.text

        input_lower = input_text.lower().strip()

        # Route to different handlers based on content
        if input_lower.startswith("calc ") or input_lower.startswith("calculate "):
            return await self._handle_calculation(input_text)
        elif input_lower.startswith("time") or input_lower.startswith("date"):
            return await self._handle_time()
        elif input_lower.startswith("help"):
            return await self._handle_help()
        else:
            return await self._handle_general(input_text)

    async def _handle_calculation(self, text: str) -> tuple[str, list[Artifact]]:
        """Handle calculation requests."""
        # Extract expression after command
        expression = text.split(" ", 1)[1] if " " in text else ""
        if not expression:
            return "Please provide an expression after 'calc'. Example: calc 2 + 2", []

        try:
            allowed_chars = set("0123456789+-*/().% ")
            if not all(c in allowed_chars for c in expression):
                return f"Invalid expression: {expression}", []

            result = eval(expression)
            return f"🧮 {expression} = {result}", []
        except Exception as e:
            return f"❌ Error: {str(e)}", []

    async def _handle_time(self) -> tuple[str, list[Artifact]]:
        """Handle time/date requests."""
        now = datetime.now()
        response = (
            f"📅 Current Date: {now.strftime('%Y-%m-%d')}\n"
            f"🕐 Current Time: {now.strftime('%H:%M:%S')}\n"
            f"📆 Day: {now.strftime('%A')}"
        )
        return response, []

    async def _handle_help(self) -> tuple[str, list[Artifact]]:
        """Handle help requests."""
        help_text = """
🤖 **Multi-Skill Agent Help**

Available commands:
- `calc <expression>` - Calculate a math expression
- `time` or `date` - Get current date and time
- `help` - Show this help message
- Any other text - Echo response

Examples:
- calc 2 + 2 * 3
- time
- Hello, world!
        """.strip()
        return help_text, []

    async def _handle_general(self, text: str) -> tuple[str, list[Artifact]]:
        """Handle general messages with echo."""
        return f"💬 You said: {text}\n\n💡 Tip: Type 'help' for available commands.", []
