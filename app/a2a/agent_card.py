"""
Agent Card generation for A2A protocol.

This module provides functionality to generate the Agent Card JSON
that describes this agent's capabilities.
"""

from typing import Any

from app.a2a.schemas import (
    AgentCapabilities,
    AgentCard,
    AgentProvider,
    AgentSkill,
    SecurityScheme,
)
from app.core.config import settings


def build_agent_card() -> AgentCard:
    """
    Build the Agent Card from application settings.

    Returns:
        AgentCard: The agent's A2A-compliant metadata card.
    """
    # Build capabilities using alias names for Pydantic
    capabilities = AgentCapabilities(
        streaming=settings.A2A_STREAMING_ENABLED,
        pushNotifications=False,  # Not implemented yet
        stateTransitionHistory=True,
    )

    # Build skills from settings
    skills: list[AgentSkill] = []
    for skill_config in settings.A2A_SKILLS:
        skill = AgentSkill(
            id=skill_config.get("id", "default"),
            name=skill_config.get("name", "Default Skill"),
            description=skill_config.get("description", "Default agent skill"),
            tags=skill_config.get("tags", []),
            examples=skill_config.get("examples"),
            inputModes=skill_config.get("input_modes"),
            outputModes=skill_config.get("output_modes"),
        )
        skills.append(skill)

    # Add default skill if none configured
    if not skills:
        skills.append(
            AgentSkill(
                id="general",
                name="General Assistant",
                description="General-purpose AI assistant capabilities",
                tags=["general", "assistant"],
                examples=["Help me with a task", "Answer my question"],
                inputModes=None,
                outputModes=None,
            )
        )

    # Build security schemes
    security_schemes: dict[str, SecurityScheme] | None = None
    security: list[dict[str, list[str]]] | None = None
    if settings.A2A_SECURITY_ENABLED:
        security_schemes = {
            "bearerAuth": SecurityScheme(
                type="http",
                scheme="bearer",
                bearerFormat="JWT",
            )
        }
        security = [{"bearerAuth": []}]

    # Build provider info
    provider: AgentProvider | None = None
    if settings.A2A_PROVIDER_NAME:
        provider = AgentProvider(
            organization=settings.A2A_PROVIDER_NAME,
            url=settings.A2A_PROVIDER_URL,
        )

    # Build the Agent Card using alias names
    agent_card = AgentCard(
        protocolVersion=settings.A2A_PROTOCOL_VERSION,
        name=settings.A2A_AGENT_NAME,
        description=settings.A2A_AGENT_DESCRIPTION,
        version=settings.A2A_AGENT_VERSION,
        capabilities=capabilities,
        defaultInputModes=settings.A2A_DEFAULT_INPUT_MODES,
        defaultOutputModes=settings.A2A_DEFAULT_OUTPUT_MODES,
        skills=skills,
        provider=provider,
        securitySchemes=security_schemes,
        security=security,
        supportsExtendedAgentCard=settings.A2A_EXTENDED_CARD_ENABLED,
        iconUrl=settings.A2A_ICON_URL,
        documentationUrl=settings.A2A_DOCUMENTATION_URL,
    )

    return agent_card


def get_agent_card_json() -> dict[str, Any]:
    """
    Get the Agent Card as a JSON-serializable dictionary.

    Returns:
        Dict[str, Any]: Agent Card data with proper field aliasing.
    """
    agent_card = build_agent_card()
    return agent_card.model_dump(by_alias=True, exclude_none=True)
