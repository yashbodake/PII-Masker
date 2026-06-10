# FastAPI Conventions — PIIMasker

## Error Raising
```python
from datetime import datetime, timezone
from fastapi import HTTPException

def raise_api_error(status_code: int, error: str, detail: str):
    raise HTTPException(
        status_code=status_code,
        detail={
            "error": error,
            "detail": detail,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )
```

## Dependency Injection for Engine
```python
# app/engine/dependencies.py
from fastapi import HTTPException
from app.engine.analyzer import get_engine
from presidio_analyzer import AnalyzerEngine

def get_analyzer() -> AnalyzerEngine:
    try:
        return get_engine()
    except RuntimeError as e:
        raise HTTPException(503, detail={"error": "ENGINE_NOT_READY", "detail": str(e), "timestamp": "..."})
```

## Timing Requests
Always measure processing time and return it in stats:
```python
import time

start = time.perf_counter()
results = engine.analyze(...)
elapsed_ms = int((time.perf_counter() - start) * 1000)
```

## Validation in Routes
Check length and empty before sending to Presidio:
```python
if not req.text.strip():
    raise_api_error(422, "EMPTY_TEXT", "Text cannot be empty.")
if len(req.text) > settings.MAX_TEXT_LENGTH:
    raise_api_error(413, "TEXT_TOO_LONG", f"Text length {len(req.text)} exceeds max {settings.MAX_TEXT_LENGTH}.")
```
