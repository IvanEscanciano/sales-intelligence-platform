"""Compatibility entrypoint for the FastAPI application.

The legacy Flask frontend was removed from this project. Keep this module so
old commands such as ``uvicorn src.app:app`` still start the FastAPI backend.
"""

from backend.main import app


__all__ = ["app"]
