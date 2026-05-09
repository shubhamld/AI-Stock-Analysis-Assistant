# AI Stock Analysis Assistant

A production-grade FastAPI + LangGraph backend that provides a streaming AI stock analysis agent with persistent conversation history. Ask questions about stock prices, historical data, balance sheets, and news — the agent fetches live data via yfinance and maintains full conversation context across sessions.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API | FastAPI, slowapi (rate limiting) |
| Agent | LangGraph, Google Gemini 2.5 Flash |
| Tools | yfinance (prices, balance sheets, news) |
| State | PostgreSQL via `langgraph-checkpoint-postgres` |
| Auth | JWT (python-jose) |
| Package Manager | uv |

## Project Structure

```
├── app/
│   ├── agent/
│   │   ├── agent.py        # LangGraph graph definition + tool binding
│   │   ├── nodes.py        # call_model, maybe_summarize, route_after_model
│   │   ├── tools.py        # yfinance tool wrappers (price, history, balance sheet, news)
│   │   ├── state.py        # LangGraph State TypedDict
│   │   └── prompts.py      # System and summary prompts
│   ├── api/
│   │   ├── routes/
│   │   │   ├── chat.py     # POST /api/chat (streaming)
│   │   │   ├── thread.py   # GET /api/thread/{threadId}
│   │   │   ├── session.py  # POST /api/session
│   │   │   ├── health.py   # GET /health/live, /health/ready
│   │   │   └── internal.py # GET /internal/graph, /internal/graph.png
│   │   ├── deps.py         # JWT verify_session dependency
│   │   └── limiter.py      # Per-user rate limiter (slowapi)
│   ├── schemas/
│   │   └── chat.py         # Request/response Pydantic models + input validation
│   ├── config.py           # Pydantic settings (reads from .env)
│   ├── database.py         # PostgreSQL connection pool + LangGraph checkpointer
│   ├── logger.py           # JSON structured logger with rotation
│   └── main.py             # FastAPI app, middleware, routers
├── tests/
│   ├── test_api.py         # API integration tests
│   ├── test_nodes.py       # Agent node unit tests
│   ├── test_tools.py       # Tool unit tests (mocked yfinance)
│   └── test_schemas.py     # Input validation tests
├── Dockerfile
├── docker-compose.yml      # Includes PostgreSQL service
├── run.py                  # Local dev entrypoint only
└── .env.example
```

## Quick Start

**Prerequisites:** Python 3.12+, uv, PostgreSQL (or Docker)

**1. Install dependencies:**
```bash
uv sync
```

**2. Configure environment:**
```bash
cp .env.example .env
# Fill in GEMINI_API_KEY, DATABASE_URL, JWT_SECRET
```

**3. Run locally:**
```bash
uv run python run.py
```

**4. Run tests:**
```bash
uv run pytest tests/ -v
```

**5. View API docs:**

Open `http://localhost:8888/docs`

## Docker

**Run with Docker Compose (PostgreSQL included):**
```bash
cp .env.example .env
# Fill in GEMINI_API_KEY and JWT_SECRET
# DATABASE_URL is not needed — docker-compose sets it automatically

docker compose up --build
```

**Build standalone:**
```bash
docker build -t stock-assistant .
docker run -p 8888:8888 --env-file .env stock-assistant
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | Yes | — | Google Gemini API key |
| `DATABASE_URL` | Yes | — | PostgreSQL connection string (not needed with docker-compose) |
| `JWT_SECRET` | Yes | — | JWT signing secret (min 32 chars) |
| `GEMINI_MODEL` | No | `gemini-2.5-flash` | Gemini model name |
| `MESSAGES_TO_KEEP` | No | `5` | Messages sent to LLM when not using summary |
| `SUMMARIZE_EVERY_N_CALLS` | No | `10` | Model calls between summary generations |
| `STREAM_TIMEOUT_SECONDS` | No | `60` | Max streaming response duration |
| `RATE_LIMIT` | No | `10/minute` | Per-user rate limit on /api/chat |
| `JWT_EXPIRY_DAYS` | No | `7` | JWT token lifetime |
| `DEBUG` | No | `false` | Enables LangChain verbose logging |

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/session` | — | Create a JWT session token |
| `POST` | `/api/chat` | JWT | Stream a chat response. Body: `{prompt, threadId, use_summary}` |
| `GET` | `/api/thread/{threadId}` | JWT | Paginated checkpoint history. Query: `?limit=50&offset=0` |
| `GET` | `/api/thread/{threadId}/message-count` | JWT | Message count for a thread |
| `GET` | `/health/live` | — | Liveness probe (always 200) |
| `GET` | `/health/ready` | — | Readiness probe (checks DB connectivity) |
| `GET` | `/internal/graph` | JWT | Agent graph as Mermaid text |

## Agent Architecture

```
START → call_model → [tool_calls?] → tools → call_model (loop)
                   → [no tool_calls] → maybe_summarize → END
```

**`call_model`** — calls Gemini with tools bound. If `use_summary=true` and a summary exists, sends only `system + summary + latest prompt` keeping LLM context bounded. Otherwise sends the last N trimmed messages.

**`maybe_summarize`** — triggers every `SUMMARIZE_EVERY_N_CALLS` model invocations. Extends the previous summary with the latest messages rather than re-summarizing the full history — keeps summarization input bounded regardless of conversation length.

**State persistence** — full message history is always preserved in PostgreSQL via LangGraph checkpointing. Messages are stored as incremental writes and reconstructed on load — no duplication, no deletions.

## Authentication

`POST /api/session` issues a stateless JWT valid for `JWT_EXPIRY_DAYS`. No credentials required — the token identifies the session, not a user account.

**Frontend pattern:** store token in `localStorage`, attach as `Authorization: Bearer <token>` on every request. On `401`, silently call `/api/session` again and retry — users never see an expiry prompt.

Rate limiting is per session token (`sub` claim), so each token has its own independent bucket.

## Production Deployment

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8888 --workers 4
```

`run.py` is for local development only. In production use the Docker image or point directly at `app.main:app`.
