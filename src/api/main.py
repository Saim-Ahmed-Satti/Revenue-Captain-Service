"""FastAPI Main Entry Point.

Sets up the app factory, mounts middleware, includes routers, handles
automatic database migration/seeding on startup, and defines global error handling.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.db.database import SessionLocal, init_db
from src.db.seed import seed_all
from src.models.application import Application
from src.api.routes import health, queue, events, worker

# Configure logging format to match premium backend standards
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events handler for database startup configuration and automatic seeding."""
    logger.info("Initializing database and models...")
    init_db()

    # Automatically seed database if empty for instant, out-of-the-box demo functionality
    db = SessionLocal()
    try:
        app_count = db.query(Application).count()
        if app_count == 0:
            logger.info("Database is empty. Automatically seeding JSON sample data...")
            seed_all(db)
        else:
            logger.info("Database already contains data (%d applications). Skipping seed.", app_count)
    except Exception as e:
        logger.exception("Failed to seed database during startup: %s", e)
    finally:
        db.close()

    yield

    logger.info("Service shutting down...")


# Create FastAPI application with descriptive OpenAPI metadata
app = FastAPI(
    title="Revenue Captain API",
    description=(
        "Prioritization engine for candidate processing and school career-office relationships. "
        "Calculates next actions, ranks queues, and runs idempotent background worker evaluations."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(health.router)
app.include_router(queue.router)
app.include_router(events.router)
app.include_router(worker.router)


# Global Error Handling
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catches all unhandled server errors and returns a sanitized JSON message."""
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error occurred.",
            "error_type": exc.__class__.__name__,
            "message": str(exc) if app.debug else "An unexpected error occurred on the server.",
        },
    )
