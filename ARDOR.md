# Ardor A2A Agent Template - AI Developer Guide

> **For AI Developer Agents**: This document contains all the necessary information for effectively developing A2A-compatible agents based on this template.

## 🎯 Quick Decision Guide

### Before Starting Development

**IMPORTANT**: Before creating a new agent, check the catalog of existing A2A agents:

👉 **[marketplace.ardor.cloud/?type=a2a](https://marketplace.ardor.cloud/?type=a2a)**

An agent may already exist that you can:
1. **Reuse directly** — connect as a Remote A2A Agent
2. **Use as a dependency** — call from your agent
3. **Use as a base** — fork and modify

Documentation on consuming external A2A agents: [A2A Quickstart: Consuming](https://google.github.io/adk-docs/a2a/quickstart-consuming/)

---

## 📋 Template Overview

| Aspect | Value |
|--------|-------|
| **Protocol** | A2A (Agent-to-Agent) v1.0 |
| **Framework** | FastAPI 0.119+ |
| **Python** | 3.13+ |
| **Package Manager** | uv |
| **ORM** | SQLAlchemy 2.0 |
| **Validation** | Pydantic v2 |
| **Streaming** | SSE (Server-Sent Events) |
| **Auth** | Bearer Token (JWT optional) |

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                       │
├─────────────────────────────────────────────────────────────┤
│  /.well-known/agent-card.json  ←  Agent Discovery (Public)  │
├─────────────────────────────────────────────────────────────┤
│                    A2A Protocol Layer                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ /v1/message │  │ /v1/tasks   │  │ /v1/tasks/:subscribe│  │
│  │   :send     │  │   /{id}     │  │                     │  │
│  │   :stream   │  │   :cancel   │  │     SSE Stream      │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
├─────────────────────────────────────────────────────────────┤
│                    A2AService Layer                          │
│         (Override process_message for custom logic)          │
├─────────────────────────────────────────────────────────────┤
│   Services  │   CRUD   │   Database   │   External APIs     │
└─────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
fastapi-template/
├── main.py                     # Entry point, lifespan, agent-card endpoint
├── pyproject.toml              # Dependencies (uv)
├── Makefile                    # Development commands
├── .env.example                # Environment template
│
├── app/
│   ├── a2a/                    # ⭐ A2A Protocol Implementation
│   │   ├── __init__.py         # Exports
│   │   ├── schemas.py          # A2A Pydantic models (Task, Message, Part, etc.)
│   │   ├── router.py           # A2A API endpoints
│   │   ├── service.py          # ⭐ A2AService - OVERRIDE THIS
│   │   ├── agent_card.py       # Agent Card generation
│   │   ├── models.py           # SQLAlchemy TaskModel
│   │   ├── adk_integration.py  # Google ADK support
│   │   └── examples/           # Example implementations
│   │       ├── echo_agent.py
│   │       ├── calculator_agent.py
│   │       └── multi_skill_agent.py
│   │
│   ├── core/                   # Configuration & Security
│   │   ├── config.py           # Settings (includes A2A config)
│   │   ├── security.py         # Bearer token auth
│   │   ├── constants.py        # Enums, constants
│   │   └── utils.py            # Logging setup
│   │
│   ├── api/                    # Additional API endpoints
│   │   └── deps.py             # Pagination, dependencies
│   │
│   ├── services/               # Business logic services
│   ├── crud/                   # Database operations
│   │   └── base.py             # Generic CRUD class
│   │
│   ├── db/                     # Database layer
│   │   ├── database.py         # Engine, session, Base
│   │   ├── deps.py             # DB dependencies
│   │   └── models/             # SQLAlchemy models
│   │
│   └── schemas/                # Shared Pydantic schemas
│       └── common.py           # Base schemas
│
└── tests/                      # Test suite
    ├── conftest.py             # Fixtures
    ├── test_agent_card.py
    ├── test_message_send.py
    ├── test_message_stream.py
    ├── test_tasks.py
    ├── test_security.py
    ├── test_service.py
    └── test_schemas.py
```

---

## 🔑 Key Files Reference

### Files to Modify When Creating an Agent

| Priority | File | What to Change |
|----------|------|----------------|
| 🔴 **Required** | `app/a2a/service.py` | Override `process_message()` |
| 🔴 **Required** | `app/core/config.py` | `A2A_AGENT_NAME`, `A2A_AGENT_DESCRIPTION`, skills |
| 🟡 **If Needed** | `app/a2a/schemas.py` | Add custom schemas |
| 🟡 **If Needed** | `app/services/` | Add business logic |
| 🟢 **Optional** | `app/db/models/` | Add data models |
| 🟢 **Optional** | `app/crud/` | Add CRUD operations |

### Read-Only Files (Do Not Modify)

| File | Reason |
|------|--------|
| `app/a2a/router.py` | Standard A2A endpoints |
| `app/a2a/agent_card.py` | Auto-generated from config |
| `app/core/security.py` | Bearer auth implementation |

---

## 🚀 Implementation Patterns

### Pattern 1: Simple Agent (Override A2AService)

The simplest way — override the `process_message` method:

```python
# app/a2a/service.py or app/services/my_agent.py

from app.a2a.service import A2AService
from app.a2a.schemas import Message, Artifact, Part

class MyAgentService(A2AService):
    """Custom agent implementation."""
    
    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        """
        Process incoming message and return response.
        
        Args:
            message: Incoming A2A message with parts
            
        Returns:
            tuple: (response_text, list_of_artifacts)
        """
        # Extract text from message parts
        input_text = "".join(p.text for p in message.parts if p.text)
        
        # Your agent logic here
        response_text = await self._do_something(input_text)
        
        # Optionally create artifacts
        artifacts = [
            Artifact(
                artifact_id="result-001",
                name="result",
                parts=[Part(data={"result": response_text})]
            )
        ]
        
        return response_text, artifacts
    
    async def _do_something(self, text: str) -> str:
        # Business logic
        return f"Processed: {text}"
```

**Registration in `main.py`**:
```python
from app.services.my_agent import MyAgentService

def get_custom_a2a_service(db: Session = Depends(get_db)) -> A2AService:
    return MyAgentService(db=db)

# In router.py replace get_a2a_service with get_custom_a2a_service
```

### Pattern 2: Google ADK Integration

For integration with Google ADK (Gemini, Claude, etc.):

```python
from app.a2a.adk_integration import ADKAgent, create_a2a_app

# Create ADK agent
agent = ADKAgent(
    name="SmartAssistant",
    description="Intelligent assistant powered by Gemini",
    model="gemini-2.0-flash",
    instruction="""You are a helpful assistant that:
    - Answers questions accurately
    - Provides code examples when asked
    - Explains complex concepts simply
    """,
)

# Convert to A2A application
a2a_app = create_a2a_app(agent)
```

### Pattern 3: Consuming External A2A Agents

Using external A2A agents from [marketplace.ardor.cloud](https://marketplace.ardor.cloud/?type=a2a):

```python
from app.a2a.adk_integration import RemoteA2aAgent

class OrchestratorService(A2AService):
    def __init__(self, db=None):
        super().__init__(db)
        
        # Connect external agents
        self.code_agent = RemoteA2aAgent(
            agent_card_url="https://code-agent.example.com/.well-known/agent-card.json",
            auth_token="external-agent-token"
        )
        self.analysis_agent = RemoteA2aAgent(
            agent_card_url="https://analysis.ardor.cloud/.well-known/agent-card.json"
        )
    
    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        # Delegate task to external agent
        task = await self.code_agent.send_message(message)
        
        # Wait for result
        result = await self.code_agent.wait_for_completion(task.id)
        
        return result.status.message.parts[0].text, []
```

### Pattern 4: Multi-Skill Agent

Agent with multiple skills:

```python
class MultiSkillAgentService(A2AService):
    SKILLS = {
        "translate": self._translate,
        "summarize": self._summarize,
        "code": self._generate_code,
    }
    
    async def process_message(self, message: Message) -> tuple[str, list[Artifact]]:
        text = "".join(p.text for p in message.parts if p.text)
        
        # Detect skill by keywords
        skill = self._detect_skill(text)
        handler = self.SKILLS.get(skill, self._default_handler)
        
        return await handler(text)
    
    def _detect_skill(self, text: str) -> str:
        text_lower = text.lower()
        if "translate" in text_lower:
            return "translate"
        elif "summarize" in text_lower or "brief" in text_lower:
            return "summarize"
        elif "code" in text_lower:
            return "code"
        return "default"
```

---

## ⚙️ Configuration Reference

### Environment Variables (.env)

```bash
# === A2A Agent Configuration ===
A2A_AGENT_NAME="My Agent"                    # Agent display name
A2A_AGENT_DESCRIPTION="Agent description"    # What agent does
A2A_AGENT_VERSION="1.0.0"                    # Semantic version
A2A_PROTOCOL_VERSION="1.0"                   # A2A protocol version

# === Capabilities ===
A2A_STREAMING_ENABLED=true                   # Enable SSE streaming
A2A_PUSH_NOTIFICATIONS_ENABLED=false         # Enable webhooks
A2A_STATE_HISTORY_ENABLED=true               # Track state transitions

# === Input/Output Modes ===
A2A_DEFAULT_INPUT_MODES=text/plain,application/json
A2A_DEFAULT_OUTPUT_MODES=text/plain,application/json

# === Security ===
A2A_SECURITY_ENABLED=true                    # Enable authentication
A2A_BEARER_TOKEN=your-secret-token           # Static bearer token
A2A_JWT_SECRET=                              # JWT secret (optional)
A2A_JWT_ALGORITHM=HS256                      # JWT algorithm

# === Database ===
DATABASE_URL=sqlite:///./app.db              # Development
# DATABASE_URL=postgresql://user:pass@host/db  # Production

# === Application ===
PROJECT_NAME="FastAPI A2A Agent"
DEBUG=false
LOG_LEVEL=INFO
```

### Adding Skills (config.py)

```python
# app/core/config.py

A2A_SKILLS: List[Dict[str, Any]] = [
    {
        "id": "code-review",
        "name": "Code Review",
        "description": "Reviews code for bugs, style, and best practices",
        "tags": ["code", "review", "quality"],
        "examples": [
            "Review this Python function",
            "Check this code for bugs",
        ],
        "inputModes": ["text/plain", "text/x-python"],
        "outputModes": ["text/plain", "application/json"],
    },
    {
        "id": "documentation",
        "name": "Documentation Generator",
        "description": "Generates documentation from code",
        "tags": ["docs", "documentation"],
        "examples": ["Document this class", "Generate README"],
    },
]
```

---

## 📊 A2A Data Structures

### Core Schemas (app/a2a/schemas.py)

```python
# Message - communication unit
Message(
    message_id: str,           # Unique ID
    role: "user" | "agent",    # Sender role
    parts: List[Part],         # Content parts
    context_id: Optional[str], # Conversation context
    task_id: Optional[str],    # Associated task
)

# Part - content container
Part(
    text: Optional[str],       # Text content
    file: Optional[FilePart],  # File (URI or bytes)
    data: Optional[dict],      # Structured JSON data
    metadata: Optional[dict],  # Additional metadata
)

# Task - work unit
Task(
    id: str,                   # Task UUID
    context_id: str,           # Context UUID
    status: TaskStatus,        # Current status
    artifacts: List[Artifact], # Output artifacts
    history: List[Message],    # Message history
)

# TaskStatus - task status
TaskStatus(
    state: TaskState,          # submitted|working|completed|failed|...
    message: Optional[Message],# Status message
    timestamp: datetime,       # When status was set
)

# TaskState enum
TaskState:
    SUBMITTED = "submitted"     # Task created
    WORKING = "working"         # Processing
    COMPLETED = "completed"     # Done successfully
    FAILED = "failed"           # Error occurred
    CANCELLED = "cancelled"     # Cancelled by user
    INPUT_REQUIRED = "input_required"  # Needs more input
    REJECTED = "rejected"       # Agent declined
    AUTH_REQUIRED = "auth_required"    # Auth needed

# Artifact - work result
Artifact(
    artifact_id: str,          # Artifact UUID
    name: Optional[str],       # Display name
    description: Optional[str],# What it contains
    parts: List[Part],         # Content parts
)
```

---

## 🔌 A2A Endpoints Reference

### Public Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/.well-known/agent-card.json` | GET | ❌ | Agent discovery |

### Protected Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/v1/message:send` | POST | ✅ | Send message, get Task |
| `/v1/message:stream` | POST | ✅ | Send message with SSE |
| `/v1/tasks/{id}` | GET | ✅ | Get task by ID |
| `/v1/tasks` | GET | ✅ | List tasks (filtered) |
| `/v1/tasks/{id}:cancel` | POST | ✅ | Cancel running task |
| `/v1/tasks/{id}:subscribe` | POST | ✅ | SSE subscription |

### Request/Response Examples

**Send Message:**
```json
// POST /v1/message:send
// Request:
{
  "message": {
    "messageId": "msg-001",
    "role": "user",
    "parts": [{"text": "Hello, agent!"}]
  }
}

// Response:
{
  "task": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "contextId": "ctx-001",
    "status": {"state": "submitted", "timestamp": "..."},
    "history": [...]
  }
}
```

**Stream Message (SSE):**
```
POST /v1/message:stream

data: {"task": {...}}
data: {"statusUpdate": {"state": "working", ...}}
data: {"statusUpdate": {"state": "completed", "final": true, ...}}
```

---

## 🧪 Testing

### Run Tests

```bash
# All tests
make test

# With coverage
make coverage

# Specific file
uv run pytest tests/test_agent_card.py -v

# All checks (lint + type + security + tests)
make check
```

### Test Fixtures (tests/conftest.py)

- `async_client` — HTTP client without authorization
- `auth_client` — HTTP client with Bearer token
- `test_db` — In-memory SQLite database
- `a2a_service` — A2AService instance
- `sample_message_request` — Sample message payload

---

## 📝 Development Checklist

When creating a new agent:

- [ ] Check [marketplace.ardor.cloud/?type=a2a](https://marketplace.ardor.cloud/?type=a2a) for existing agents
- [ ] Update `A2A_AGENT_NAME` and `A2A_AGENT_DESCRIPTION` in config
- [ ] Define agent skills in `A2A_SKILLS`
- [ ] Create a service inheriting from `A2AService`
- [ ] Override the `process_message()` method
- [ ] Add business logic to `app/services/`
- [ ] Write tests in `tests/`
- [ ] Update `.env.example`
- [ ] Verify Agent Card: `GET /.well-known/agent-card.json`
- [ ] Test endpoints via curl/httpx

---

## 🔗 Resources

- **A2A Protocol Spec**: https://a2a-protocol.org/latest/
- **Google ADK Docs**: https://google.github.io/adk-docs/
- **A2A Exposing Guide**: https://google.github.io/adk-docs/a2a/quickstart-exposing/
- **A2A Consuming Guide**: https://google.github.io/adk-docs/a2a/quickstart-consuming/
- **Ardor A2A Marketplace**: https://marketplace.ardor.cloud/?type=a2a
