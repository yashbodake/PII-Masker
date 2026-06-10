from datetime import datetime, timezone
from fastapi import HTTPException

def raise_api_error(status_code: int, error: str, detail: str) -> None:
    """Raise HTTPException with standard error JSON payload format."""
    raise HTTPException(
        status_code=status_code,
        detail={
            "error": error,
            "detail": detail,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
    )
