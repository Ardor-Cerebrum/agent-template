# FastAPI A2A Agent Template

A modern, production-ready FastAPI template with **A2A (Agent-to-Agent) Protocol** support, enabling seamless communication between AI agents.

## 🚀 Features

- **A2A Protocol**: Full compliance with the Agent-to-Agent protocol specification
- **FastAPI**: Modern, fast web framework for building APIs
- **Google ADK Integration**: Support for Google's Agent Development Kit
- **SSE Streaming**: Real-time task updates via Server-Sent Events
- **SQLAlchemy**: Powerful ORM with type hints support
- **Pydantic**: Data validation using Python type annotations
- **Bearer Authentication**: Secure API access with JWT/token support
- **Code Quality**: Pre-configured with Black and isort
- **Documentation**: Auto-generated OpenAPI/Swagger docs

## 🤖 A2A Protocol

This template implements the [A2A Protocol](https://a2a-protocol.org/latest/), an open standard for AI agent communication maintained by the Linux Foundation.

### A2A Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/.well-known/agent-card.json` | GET | Agent discovery (public) |
| `/v1/message:send` | POST | Send message to agent |
| `/v1/message:stream` | POST | Send message with SSE streaming |
| `/v1/tasks/{id}` | GET | Get task by ID |
| `/v1/tasks` | GET | List tasks with filtering |
| `/v1/tasks/{id}:cancel` | POST | Cancel a running task |
| `/v1/tasks/{id}:subscribe` | POST | Subscribe to task updates |

### Agent Card

The Agent Card is discoverable at `/.well-known/agent-card.json` and describes:
- Agent name, description, and version
- Supported capabilities (streaming, notifications)
- Available skills and their input/output modes
- Authentication requirements

## 📁 Project Structure

```
fastapi-template/
├── app/
│   ├── a2a/                # A2A Protocol implementation
│   │   ├── schemas.py      # A2A data structures
│   │   ├── router.py       # A2A API endpoints
│   │   ├── service.py      # Task processing logic
│   │   ├── agent_card.py   # Agent Card generation
│   │   ├── models.py       # SQLAlchemy models
│   │   ├── adk_integration.py  # Google ADK support
│   │   └── examples/       # Example agent implementations
│   ├── api/                # API layer
│   ├── core/               # Core configuration
│   │   ├── config.py       # Settings with A2A config
│   │   └── security.py     # Bearer authentication
│   ├── crud/               # Database CRUD operations
│   ├── db/                 # Database layer
│   ├── schemas/            # Pydantic schemas
│   └── services/           # Business logic layer
├── main.py                 # FastAPI application
├── pyproject.toml          # Dependencies
├── .env.example            # Environment template
└── README.md
```

## 🛠️ Quick Start

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) - Fast Python package manager

### Installation

```bash
# Install uv if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies (creates .venv automatically)
uv sync

# Install with development dependencies
uv sync --extra dev
```

### Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env and configure:
# - A2A_AGENT_NAME: Your agent's name
# - A2A_AGENT_DESCRIPTION: What your agent does
# - A2A_BEARER_TOKEN: Authentication token (generate one!)
# - DATABASE_URL: Your database connection
```

### Running the Application

```bash
# Run the development server
uv run uvicorn main:app --reload

# The API will be available at http://localhost:8000
# Agent Card: http://localhost:8000/.well-known/agent-card.json
# API docs: http://localhost:8000/docs
```

## 🤖 Creating Custom Agents

### Option 1: Override A2AService

```python
from app.a2a.service import A2AService
from app.a2a.schemas import Message, Artifact

class MyAgentService(A2AService):
    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        # Extract input
        input_text = "".join(p.text for p in message.parts if p.text)
        
        # Your agent logic here
        response = f"Processed: {input_text}"
        artifacts = []
        
        return response, artifacts
```

### Option 2: Use Google ADK

```python
from app.a2a.adk_integration import ADKAgent, create_a2a_app

# Create an ADK agent
agent = ADKAgent(
    name="MyAgent",
    description="An intelligent assistant",
    model="gemini-2.0-flash",
    instruction="You are a helpful assistant.",
)

# Convert to A2A app
a2a_app = create_a2a_app(agent)
```

### Example Agents

See `app/a2a/examples/` for ready-to-use examples:
- `EchoAgentService`: Simple echo agent
- `CalculatorAgentService`: Math calculator with artifacts
- `MultiSkillAgentService`: Multi-skill routing agent


## 🏗️ Architecture

This template follows a layered architecture pattern:

```
┌─────────────────┐
│   API Layer     │  ← FastAPI routes, request/response handling
├─────────────────┤
│ Services Layer  │  ← Business logic, external API calls
├─────────────────┤
│   CRUD Layer    │  ← Database operations, data access
├─────────────────┤
│ Database Layer  │  ← SQLAlchemy models, database connection
└─────────────────┘
```

### Layer Responsibilities

- **API Layer** (`app/api/`): HTTP endpoints, request validation, response formatting
- **A2A Layer** (`app/a2a/`): A2A protocol implementation, agent logic
- **Services Layer** (`app/services/`): Business logic, workflow orchestration
- **CRUD Layer** (`app/crud/`): Database operations, data access patterns
- **Database Layer** (`app/db/`): Models, database configuration, connections
- **Schemas** (`app/schemas/`): Data validation, serialization models
- **Core** (`app/core/`): Configuration, security, constants

## 🔐 Authentication

Protected A2A endpoints require Bearer token authentication:

```bash
# Set your token in .env
A2A_BEARER_TOKEN=your-secure-token

# Or generate one
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Call protected endpoints with:
```bash
curl -H "Authorization: Bearer your-token" \
     http://localhost:8000/v1/tasks
```

## 📡 Testing A2A Endpoints

### Get Agent Card
```bash
curl http://localhost:8000/.well-known/agent-card.json | jq
```

### Send a Message
```bash
curl -X POST http://localhost:8000/v1/message:send \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "message": {
      "messageId": "msg-1",
      "role": "user",
      "parts": [{"text": "Hello, agent!"}]
    }
  }'
```

### Stream a Message
```bash
curl -X POST http://localhost:8000/v1/message:stream \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-token" \
  -d '{
    "message": {
      "messageId": "msg-2",
      "role": "user",
      "parts": [{"text": "Process this with streaming"}]
    }
  }'
```

### Database Configuration

**PostgreSQL (Production)**
```env
DATABASE_URL=postgresql://user:password@localhost:5432/dbname
```

**MySQL**
```env
DATABASE_URL=mysql://user:password@localhost:3306/dbname
```

## 📚 A2A Resources

- [A2A Protocol Specification](https://a2a-protocol.org/latest/)
- [Google ADK Documentation](https://google.github.io/adk-docs/)
- [A2A Quickstart: Exposing Agents](https://google.github.io/adk-docs/a2a/quickstart-exposing/)
- [A2A Quickstart: Consuming Agents](https://google.github.io/adk-docs/a2a/quickstart-consuming/)

## 🚀 Deployment

### Using Docker (Recommended)

```bash
# Build the Docker image
docker build -t fastapi-a2a-agent .

# Run the container
docker run -p 8000:1337 \
  -e A2A_AGENT_NAME="My Agent" \
  -e A2A_BEARER_TOKEN="your-token" \
  fastapi-a2a-agent

# Or use docker-compose if you have a docker-compose.yml file
docker-compose up
```

The Dockerfile uses `uv` for fast dependency installation.
