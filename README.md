# AI Stock Analysis Assistant — Backend

A FastAPI + LangGraph backend that provides a streaming AI stock analysis agent with persistent conversation history.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| API | FastAPI, slowapi (rate limiting) |
| Agent | LangGraph, Google Gemini 2.5 Flash |
| Tools | yfinance (prices, balance sheets, news) |
| State | PostgreSQL via `langgraph-checkpoint-postgres` |
| Auth | JWT (python-jose) |

## Project Structure

```
backend/
├── app/
│   ├── agent/
│   │   ├── agent.py        # LangGraph graph definition
│   │   ├── nodes.py        # call_model, maybe_summarize, route_after_model
│   │   ├── tools.py        # yfinance tool wrappers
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
│   │   └── limiter.py      # slowapi rate limiter setup
│   ├── schemas/
│   │   └── chat.py         # Request/response Pydantic models
│   ├── config.py           # Pydantic settings (reads from .env)
│   ├── database.py         # PostgreSQL connection pool + checkpointer
│   ├── logger.py           # JSON structured logger with rotation
│   └── main.py             # FastAPI app factory, middleware, routers
├── tests/
│   ├── test_api.py         # API integration tests
│   ├── test_nodes.py       # Agent node unit tests
│   ├── test_tools.py       # Tool unit tests (mocked yfinance)
│   └── test_schemas.py     # Input validation tests
├── run.py                  # Dev entrypoint (local only)
├── .env.example            # Environment variable template
└── pyproject.toml
```

## Setup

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

Or with uvicorn directly:
```bash
uv run uvicorn app.main:app --reload --port 8888
```

**4. Run tests:**
```bash
uv run pytest tests/ -v
```

## Environment Variables

See `.env.example` for the full list. Required:

| Variable | Description |
|----------|-------------|
| `GEMINI_API_KEY` | Google Gemini API key |
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET` | Secret for signing JWT tokens (min 32 chars) |

Optional (with defaults):

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name |
| `MESSAGES_TO_KEEP` | `5` | Messages sent to LLM when not using summary |
| `SUMMARIZE_EVERY_N_CALLS` | `10` | Model calls between summary generations |
| `STREAM_TIMEOUT_SECONDS` | `60` | Max seconds for a streaming response |
| `RATE_LIMIT` | `10/minute` | Per-user rate limit on /api/chat (falls back to IP for unauthenticated requests) |
| `DEBUG` | `false` | Enables LangChain verbose logging |

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/session` | — | Create a JWT session token |
| `POST` | `/api/chat` | JWT | Stream a chat response |
| `GET` | `/api/thread/{threadId}` | JWT | Get paginated checkpoint history |
| `GET` | `/api/thread/{threadId}/message-count` | JWT | Get message count for a thread |
| `GET` | `/health/live` | — | Liveness probe (always 200) |
| `GET` | `/health/ready` | — | Readiness probe (checks DB) |
| `GET` | `/internal/graph` | JWT | Agent graph as Mermaid text |
| `GET` | `/internal/graph.png` | JWT | Agent graph rendered as PNG |

## Agent Architecture

```
START → call_model → [tool_calls?] → tools → call_model (loop)
                   → [no tool_calls] → maybe_summarize → END
```

- **`call_model`**: Trims message history in-memory before LLM call. If `use_summary=true` and a summary exists, sends only `system + summary + latest prompt` instead of full history.
- **`maybe_summarize`**: Triggers every `SUMMARIZE_EVERY_N_CALLS` model invocations. Generates a rolling summary by extending the previous summary with the latest messages — keeping summarization input bounded regardless of conversation length.
- Full message history is always preserved in PostgreSQL. No messages are ever deleted from checkpoints.

## Authentication & Token Refresh

The backend uses stateless JWT tokens. `POST /api/session` issues a new token valid for `JWT_EXPIRY_DAYS` (default 7 days) — no credentials required.

**Frontend integration pattern:**

1. On app load, call `POST /api/session` and store the token in `localStorage`
2. Attach it to every request: `Authorization: Bearer <token>`
3. On any `401` response, silently call `POST /api/session` again, store the new token, and retry the original request

This means users never see an expiry prompt — the FE handles renewal transparently.

Rate limiting is per `user_id` (the `sub` claim in the JWT), so each session token has its own independent bucket. Unauthenticated requests fall back to IP-based limiting.

---

## Docker

**Run with Docker Compose (includes PostgreSQL):**
```bash
# From the AI Stock Analysis Assistant/ directory
cp backend/.env.example backend/.env
# Fill in GEMINI_API_KEY and JWT_SECRET in backend/.env

docker compose up --build
```

The `DATABASE_URL` is overridden by docker-compose to point at the `db` service — you don't need to set it in `.env` when using compose.

**Build the image standalone:**
```bash
cd backend
docker build -t stock-assistant-backend .
docker run -p 8888:8888 --env-file .env stock-assistant-backend
```

## Production Deployment

Point directly at `app.main:app` — do not use `run.py`:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8888 --workers 4
```

`run.py` is a local dev convenience only. In production, use the Docker image or point a process manager (gunicorn, supervisor) at `app.main:app`.
