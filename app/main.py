import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.engine.analyzer import init_engine
from app.engine.router_analyze import router as analyze_router
from app.redactor.router_redact import router as redact_router

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("app.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events manager for the FastAPI application."""
    logger.info("Starting up FastAPI application...")
    init_engine()
    yield
    logger.info("Shutting down FastAPI application...")

app = FastAPI(
    title="PIIMasker",
    description="PII Masking & Sensitive Data Redaction API",
    version="1.0.0",
    lifespan=lifespan
)

# Register routers
app.include_router(analyze_router)
app.include_router(redact_router)

@app.get("/dashboard")
def get_dashboard() -> FileResponse:
    """Serve the HTML dashboard page."""
    return FileResponse("app/static/index.html")

# Mount static files directory
app.mount("/static", StaticFiles(directory="app/static"), name="static")

@app.get("/")
def read_root():
    """Root endpoint returning basic metadata."""
    return {
        "app": "PIIMasker",
        "description": "API for PII and security-sensitive data redaction",
        "documentation": "/docs"
    }
