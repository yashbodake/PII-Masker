from fastapi import HTTPException
from app.engine.analyzer import get_engine
from presidio_analyzer import AnalyzerEngine
from app.utils.errors import raise_api_error

def get_analyzer() -> AnalyzerEngine:
    """FastAPI dependency to retrieve the AnalyzerEngine singleton.

    Raises a 503 if the engine fails to load.
    """
    try:
        return get_engine()
    except RuntimeError as e:
        raise_api_error(503, "ENGINE_NOT_READY", str(e))
