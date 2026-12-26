# HR Agent Harness Platform

A modular monolith backend for building, running, and evaluating HR recruitment agents. The platform separates core agent infrastructure (LLM Gateway, Agent Runtime, Tool Registry) from downstream HR workflows and developer evaluation tooling.

---

## 1. Project Overview

The platform is designed around two complementary harnesses sharing a common core:

- **HR Task Agent Harness:** Executes recruitment-assistance tasks such as candidate lookup, CV analysis, and JD matching under strict tool permissions and human-in-the-loop oversight.
- **Developer Evaluation Harness (planned):** Benchmarks agent quality, detects regressions, and analyzes execution traces using controlled datasets.

Current implementation covers **Phase 0 through Phase 2 (MVP)**: FastAPI foundation, provider-agnostic LLM Gateway with Ollama support, and a controlled Agent Runtime loop with schema-validated tool execution.

---

## 2. Architecture Overview

```text
app/
├── main.py                         # FastAPI application and lifespan management
├── core/
│   ├── config.py                   # Pydantic Settings loaded from .env
│   └── logging.py                  # Application-wide logging setup
├── api/
│   ├── router.py                   # Versioned API router (/api/v1)
│   └── v1/
│       ├── health.py               # GET /api/v1/health
│       └── agents.py               # POST /api/v1/agents/run
├── infrastructure/
│   └── llm/
│       ├── schemas.py              # LLMMessage, LLMRequest, LLMResponse, ToolCall
│       ├── exceptions.py           # Normalized LLM and provider exceptions
│       ├── registry.py             # ModelConfig and ModelRegistry
│       ├── gateway.py              # Provider-agnostic LLMGateway
│       ├── container.py            # Default gateway factory
│       └── providers/
│           ├── base.py             # LLMProvider abstract interface
│           └── ollama.py           # Ollama /api/chat provider
└── harness/
    └── core/
        ├── runtime/
        │   ├── config.py           # AgentConfig (iterations, allowlist, timeouts)
        │   ├── state.py            # AgentState and AgentResult
        │   └── agent.py            # AgentRuntime execution loop
        └── tools/
            ├── base.py             # BaseTool abstract interface
            ├── schemas.py          # ToolResult schema
            ├── exceptions.py       # Tool registry exceptions
            ├── registry.py         # ToolRegistry (allowlist, validation, timeout)
            └── mock_tools.py       # Synthetic GetCandidateProfileTool
```

### Architectural Principles

- **Provider-agnostic:** The agent runtime communicates exclusively through `LLMGateway` and model aliases (e.g., `hr-local`), never calling provider SDKs directly.
- **Controlled tool execution:** Every tool call is checked against `allowed_tools`, validated against a Pydantic `args_schema`, and bounded by execution timeouts.
- **Human-in-the-loop:** Agents assist with information retrieval and structured analysis; final hiring decisions remain with human reviewers.

---

## 3. Tech Stack

| Component | Technology | Role |
| --- | --- | --- |
| Language | Python 3.12 | Core runtime |
| Environment | Conda (`hr-harness`) | Environment and Python management |
| Web Framework | FastAPI + Uvicorn | REST API and ASGI server |
| Validation | Pydantic v2 + pydantic-settings | Request/response and config validation |
| HTTP Client | HTTPX | Asynchronous LLM provider requests |
| Local LLM | Ollama | Local model inference (`/api/chat`) |
| Testing | pytest, pytest-asyncio, respx | Unit and mocked HTTP integration tests |
| Linting | Ruff | Static analysis and formatting checks |

---

## 4. Conda Setup

### Option A: Create from `environment.yml`

```powershell
conda env create -f environment.yml
conda activate hr-harness
```

### Option B: Manual Setup

```powershell
conda create -n hr-harness python=3.12 -y
conda activate hr-harness
python -m pip install --upgrade pip
pip install fastapi "uvicorn[standard]" pydantic pydantic-settings httpx pytest pytest-asyncio respx ruff
```

Verify the active environment:

```powershell
python --version
ruff --version
pytest --version
```

---

## 5. Environment Variables

Copy `.env.example` to `.env` before running the service locally:

```powershell
Copy-Item .env.example .env
```

| Variable | Default | Description |
| --- | --- | --- |
| `APP_NAME` | `HR Agent Harness Platform` | FastAPI application title |
| `APP_ENV` | `development` | Runtime environment name |
| `DEBUG` | `true` | Enables debug mode and verbose logging |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Base URL for local Ollama server |
| `DEFAULT_MODEL` | `hr-local` | Default model alias resolved by `ModelRegistry` |

Never commit `.env` or any credentials to version control.

---

## 6. How to Run FastAPI

Activate the Conda environment and start the development server:

```powershell
conda activate hr-harness
uvicorn app.main:app --reload
```

Available endpoints:

- `GET http://127.0.0.1:8000/api/v1/health` - Service health check
- `POST http://127.0.0.1:8000/api/v1/agents/run` - Execute an agent task synchronously
- `GET http://127.0.0.1:8000/docs` - Interactive OpenAPI (Swagger) documentation

Example request to `POST /api/v1/agents/run`:

```json
{
  "agent_name": "demo-agent",
  "task": "Find candidate C001 and summarize their profile"
}
```

Note: Live execution of `/api/v1/agents/run` requires a running Ollama instance with the configured model pulled (e.g., `ollama pull llama3.2`).

---

## 7. How to Run Tests

Run linting and the automated unit test suite from the repository root:

```powershell
conda activate hr-harness
ruff check .
pytest -q
```

All 22 unit tests use mocked HTTP/provider responses (`respx` and in-memory stubs) and run without requiring a live Ollama server.

---

## 8. Phase Roadmap

| Phase | Scope | Status |
| --- | --- | --- |
| Phase 0 | Project foundation, configuration, logging, health endpoint | Completed |
| Phase 1 | LLM Gateway, `ModelRegistry`, `OllamaProvider`, normalized schemas | Completed |
| Phase 2 | `AgentRuntime` loop, `ToolRegistry`, allowlist, validation, mock tool | Completed |
| Phase 3 | Context management, token budgets, persistent state, checkpoints | Planned |
| Phase 4 | Guardrails, RBAC, human approval workflows, audit logging | Planned |
| Phase 5 | Developer Evaluation Harness (datasets, metrics, regression detection) | Planned |
| Phase 6 | Observability, structured tracing, retries, cost tracking | Planned |
| Phase 7 | HR workflows (CV parsing, JD matching, evidence-based scoring) | Planned |
| Phase 8 | Production hardening, database migrations, CI/CD, deployment | Planned |

---

## 9. Git Workflow

- `main`: Protected production branch. Only accepts reviewed merges.
- `develop`: Integration branch for completed features.
- `feature/<scope>`: Short-lived branches created from `develop` for each phase or feature.

Commits follow **Conventional Commits**:

```text
<type>(<scope>): <short description>
```

Examples: `feat(core): initialize FastAPI foundation`, `feat(llm): implement OllamaProvider and LLMGateway`, `test(agent): cover runtime and tool execution`.

---

## 10. Known Limitations

- **In-memory state only:** `AgentState` and `ModelRegistry` are stored in memory; persistence and checkpoints are deferred to Phase 3.
- **Synchronous agent endpoint:** `POST /api/v1/agents/run` waits for completion rather than queueing background jobs.
- **Mock HR data:** `GetCandidateProfileTool` serves synthetic candidate records (`C001`, `C002`) for runtime verification; real CV parsing and database integration belong to later phases.
- **No authentication or RBAC:** Security, audit logs, and production deployment controls are scheduled for Phase 4 and Phase 8.
