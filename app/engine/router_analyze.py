import time
from typing import Dict, Any
from fastapi import APIRouter, Depends, Response
from presidio_analyzer import AnalyzerEngine

from app.config import settings
from app.engine.dependencies import get_analyzer
from app.engine.schemas import (
    AnalyzeRequestSchema,
    AnalyzeResponseSchema,
    EntitiesResponseSchema,
    HealthResponseSchema
)
from app.engine.catalog import ENTITY_CATALOG, VALID_ENTITIES
from app.engine.analyzer import get_engine, get_init_error
from app.utils.errors import raise_api_error

router = APIRouter()
START_TIME = time.time()

@router.post("/analyze", response_model=AnalyzeResponseSchema, response_model_exclude_none=True)
def analyze(
    req: AnalyzeRequestSchema,
    analyzer: AnalyzerEngine = Depends(get_analyzer)
) -> Dict[str, Any]:
    """Analyze text for PII entities without redacting."""
    # 1. Check for empty text
    if not req.text.strip():
        raise_api_error(422, "EMPTY_TEXT", "Text cannot be empty.")
        
    # 2. Check for text length
    if len(req.text) > settings.MAX_TEXT_LENGTH:
        raise_api_error(
            413,
            "TEXT_TOO_LONG",
            f"Text length {len(req.text)} exceeds max {settings.MAX_TEXT_LENGTH}."
        )
        
    # 3. Validate entity filter list
    if req.entities:
        invalid_entities = [entity for entity in req.entities if entity not in VALID_ENTITIES]
        if invalid_entities:
            raise_api_error(
                422,
                "INVALID_ENTITY",
                f"Unknown entity type in filter list: {', '.join(invalid_entities)}"
            )
            
    # 4. Measure processing time
    start_time = time.perf_counter()
    
    supported_by_engine = [
        entity
        for rec in analyzer.registry.get_recognizers(language="en", all_fields=True)
        for entity in rec.supported_entities
    ]
    supported_set = set(supported_by_engine)
    
    if req.entities:
        engine_entities = [e for e in req.entities if e in supported_set]
    else:
        engine_entities = [e for e in VALID_ENTITIES if e in supported_set]
        
    if not engine_entities:
        results = []
    else:
        results = analyzer.analyze(
            text=req.text,
            entities=engine_entities,
            language=req.language,
            score_threshold=settings.MIN_SCORE
        )
        
    elapsed_ms = int((time.perf_counter() - start_time) * 1000)
    
    # 5. Build detections list
    detections = []
    entity_counts: Dict[str, int] = {}
    for result in results:
        entity_type = result.entity_type
        entity_counts[entity_type] = entity_counts.get(entity_type, 0) + 1
        
        detection: Dict[str, Any] = {
            "entity_type": entity_type,
            "start": result.start,
            "end": result.end,
            "score": result.score,
        }
        if settings.SHOW_MATCHED_TEXT:
            detection["matched_text"] = req.text[result.start:result.end]
            
        detections.append(detection)
        
    # 6. Build stats
    stats = {
        "total_detections": len(detections),
        "entity_counts": entity_counts,
        "processing_ms": elapsed_ms
    }
    
    return {
        "detections": detections,
        "stats": stats
    }

@router.get("/entities", response_model=EntitiesResponseSchema)
def get_entities() -> Dict[str, Any]:
    """List all supported entity types grouped by category."""
    total_count = sum(len(group) for group in ENTITY_CATALOG.values())
    return {
        "groups": ENTITY_CATALOG,
        "total": total_count
    }

@router.get("/health")
def health(response: Response) -> Dict[str, Any]:
    """Liveness check and engine status."""
    init_error = get_init_error()
    if init_error:
        response.status_code = 503
        return {
            "status": "degraded",
            "engine_ready": False,
            "error": f"spaCy model en_core_web_lg not found. Run: python -m spacy download en_core_web_lg. Original error: {init_error}"
        }
        
    try:
        analyzer = get_engine()
        from app.recognizers.registry import get_all_custom_recognizers
        total_recognizers = len(analyzer.registry.get_recognizers(language="en", all_fields=True))
        custom_recognizers = len(get_all_custom_recognizers())
        
        return {
            "status": "ok",
            "engine_ready": True,
            "spacy_model": "en_core_web_lg",
            "total_recognizers": total_recognizers,
            "custom_recognizers": custom_recognizers,
            "uptime_seconds": int(time.time() - START_TIME)
        }
    except Exception as e:
        response.status_code = 503
        return {
            "status": "degraded",
            "engine_ready": False,
            "error": str(e)
        }
