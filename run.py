from app.main import app  # noqa: F401 — ASGI entrypoint for gunicorn/uvicorn

if __name__ == "__main__":
    # Dev only — never run this path in production
    import uvicorn
    from app.config import settings

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8888,
        reload=True,
        log_level="debug" if settings.debug else "info",
    )
