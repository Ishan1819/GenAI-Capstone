"""Vercel entrypoint: exposes the FastAPI app from app/main.py (locally, keep using `uvicorn app.main:app`)."""
from app.main import app  # noqa: F401
