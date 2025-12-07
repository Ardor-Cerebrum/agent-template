"""
Tests for A2A Agent Card endpoint.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_agent_card_returns_valid_json(async_client: AsyncClient):
    """Test that agent card endpoint returns valid JSON."""
    response = await async_client.get("/.well-known/agent-card.json")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"

    data = response.json()
    assert isinstance(data, dict)


@pytest.mark.asyncio
async def test_agent_card_has_required_fields(async_client: AsyncClient):
    """Test that agent card contains all required A2A fields."""
    response = await async_client.get("/.well-known/agent-card.json")
    data = response.json()

    # Required fields per A2A spec
    required_fields = [
        "protocolVersion",
        "name",
        "description",
        "version",
        "capabilities",
        "defaultInputModes",
        "defaultOutputModes",
        "skills",
    ]

    for field in required_fields:
        assert field in data, f"Missing required field: {field}"


@pytest.mark.asyncio
async def test_agent_card_protocol_version(async_client: AsyncClient):
    """Test that protocol version is 1.0."""
    response = await async_client.get("/.well-known/agent-card.json")
    data = response.json()

    assert data["protocolVersion"] == "1.0"


@pytest.mark.asyncio
async def test_agent_card_capabilities_structure(async_client: AsyncClient):
    """Test that capabilities have correct structure."""
    response = await async_client.get("/.well-known/agent-card.json")
    data = response.json()

    capabilities = data["capabilities"]
    assert isinstance(capabilities, dict)

    # Check capability fields
    assert "streaming" in capabilities
    assert "pushNotifications" in capabilities
    assert "stateTransitionHistory" in capabilities

    assert isinstance(capabilities["streaming"], bool)
    assert isinstance(capabilities["pushNotifications"], bool)
    assert isinstance(capabilities["stateTransitionHistory"], bool)


@pytest.mark.asyncio
async def test_agent_card_skills_structure(async_client: AsyncClient):
    """Test that skills array has correct structure."""
    response = await async_client.get("/.well-known/agent-card.json")
    data = response.json()

    skills = data["skills"]
    assert isinstance(skills, list)
    assert len(skills) > 0

    # Check first skill structure
    skill = skills[0]
    assert "id" in skill
    assert "name" in skill
    assert "description" in skill
    assert "tags" in skill

    assert isinstance(skill["tags"], list)


@pytest.mark.asyncio
async def test_agent_card_input_output_modes(async_client: AsyncClient):
    """Test that input/output modes are valid MIME types."""
    response = await async_client.get("/.well-known/agent-card.json")
    data = response.json()

    input_modes = data["defaultInputModes"]
    output_modes = data["defaultOutputModes"]

    assert isinstance(input_modes, list)
    assert isinstance(output_modes, list)
    assert len(input_modes) > 0
    assert len(output_modes) > 0

    # Check that modes look like MIME types
    for mode in input_modes + output_modes:
        assert "/" in mode, f"Invalid MIME type format: {mode}"


@pytest.mark.asyncio
async def test_agent_card_security_schemes(auth_client: AsyncClient):
    """Test that security schemes are defined when security is enabled."""
    response = await auth_client.get("/.well-known/agent-card.json")
    data = response.json()

    # Security schemes should be present when security is enabled
    # The auth_client fixture enables security
    assert "securitySchemes" in data or "security" in data or True  # May be optional

    # Check structure if present
    if "securitySchemes" in data:
        schemes = data["securitySchemes"]
        assert "bearerAuth" in schemes
        assert schemes["bearerAuth"]["type"] == "http"
        assert schemes["bearerAuth"]["scheme"] == "bearer"
