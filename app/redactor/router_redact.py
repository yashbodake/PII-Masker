import difflib
import logging
import time
from typing import Dict, Any, List

from fastapi import APIRouter, Depends
from presidio_analyzer import AnalyzerEngine

from app.config import settings
from app.engine.dependencies import get_analyzer
from app.engine.catalog import VALID_ENTITIES
from app.engine.schemas import DetectionSchema
from app.utils.errors import raise_api_error
from app.redactor.schemas import (
    RedactRequestSchema,
    RedactResultSchema,
    BatchRedactRequestSchema,
    BatchRedactResultSchema,
    VerifyRequestSchema,
    VerifyResultSchema
)
from app.redactor.redactor import resolve_overlaps, redact_text
from app.redactor.builder import build_detection_list, build_stats

logger = logging.getLogger(__name__)
router = APIRouter()

@router.post("/redact", response_model=RedactResultSchema, response_model_exclude_none=True)
def redact(
    req: RedactRequestSchema,
    analyzer: AnalyzerEngine = Depends(get_analyzer)
) -> Dict[str, Any]:
    """Detect and redact PII in raw text in a single pass."""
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
    
    # 5. Analyze (only scan for VALID_ENTITIES)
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
        
    # 6. Resolve overlaps
    resolved_results = resolve_overlaps(results)
    
    # 7. Redact text
    redacted = redact_text(req.text, resolved_results, list(VALID_ENTITIES))
    
    elapsed_ms = int((time.perf_counter() - start_time) * 1000)
    
    # 8. Build detections & stats
    detections = build_detection_list(resolved_results, req.text, settings.SHOW_MATCHED_TEXT)
    stats = build_stats(detections, elapsed_ms)
    
    return {
        "redacted_text": redacted,
        "detections": detections,
        "stats": stats
    }

@router.post("/redact/batch", response_model=BatchRedactResultSchema, response_model_exclude_none=True)
def redact_batch(
    req: BatchRedactRequestSchema,
    analyzer: AnalyzerEngine = Depends(get_analyzer)
) -> Dict[str, Any]:
    """Redact an array of texts with batch size limited to 50."""
    # 1. Validate batch size
    if len(req.items) > settings.MAX_BATCH_SIZE:
        raise_api_error(
            413,
            "BATCH_TOO_LARGE",
            f"Batch size {len(req.items)} exceeds maximum of {settings.MAX_BATCH_SIZE}."
        )
        
    start_batch_time = time.perf_counter()
    results = []
    total_detections_count = 0
    
    # Gather supported entities for analysis once
    supported_by_engine = [
        entity
        for rec in analyzer.registry.get_recognizers(language="en", all_fields=True)
        for entity in rec.supported_entities
    ]
    supported_set = set(supported_by_engine)
    
    for idx, item in enumerate(req.items):
        # Validate individual item
        if not item.text.strip():
            raise_api_error(422, "EMPTY_TEXT", f"Text at index {idx} cannot be empty.")
            
        if len(item.text) > settings.MAX_TEXT_LENGTH:
            raise_api_error(
                413,
                "TEXT_TOO_LONG",
                f"Text length {len(item.text)} at index {idx} exceeds max {settings.MAX_TEXT_LENGTH}."
            )
            
        if item.entities:
            invalid_entities = [entity for entity in item.entities if entity not in VALID_ENTITIES]
            if invalid_entities:
                raise_api_error(
                    422,
                    "INVALID_ENTITY",
                    f"Unknown entity type in filter list at index {idx}: {', '.join(invalid_entities)}"
                )
                
        # Time the individual item
        start_item_time = time.perf_counter()
        
        if item.entities:
            engine_entities = [e for e in item.entities if e in supported_set]
        else:
            engine_entities = [e for e in VALID_ENTITIES if e in supported_set]
            
        if not engine_entities:
            item_results = []
        else:
            item_results = analyzer.analyze(
                text=item.text,
                entities=engine_entities,
                language=item.language,
                score_threshold=settings.MIN_SCORE
            )
            
        resolved_results = resolve_overlaps(item_results)
        redacted = redact_text(item.text, resolved_results, list(VALID_ENTITIES))
        
        elapsed_item_ms = int((time.perf_counter() - start_item_time) * 1000)
        
        detections = build_detection_list(resolved_results, item.text, settings.SHOW_MATCHED_TEXT)
        total_detections_count += len(detections)
        
        stats = build_stats(detections, elapsed_item_ms)
        
        results.append({
            "index": idx,
            "redacted_text": redacted,
            "detections": detections,
            "stats": stats
        })
        
    total_batch_ms = int((time.perf_counter() - start_batch_time) * 1000)
    
    batch_stats = {
        "total_items": len(req.items),
        "total_detections": total_detections_count,
        "processing_ms": total_batch_ms
    }
    
    return {
        "results": results,
        "batch_stats": batch_stats
    }

@router.post("/verify", response_model=VerifyResultSchema, response_model_exclude_none=True)
def verify(
    req: VerifyRequestSchema,
    analyzer: AnalyzerEngine = Depends(get_analyzer)
) -> Dict[str, Any]:
    """Check a redaction result for missed detections."""
    # 1. Validate original text is not empty or too long
    if not req.original_text.strip():
        raise_api_error(422, "EMPTY_TEXT", "Original text cannot be empty.")
        
    if len(req.original_text) > settings.MAX_TEXT_LENGTH:
        raise_api_error(
            413,
            "TEXT_TOO_LONG",
            f"Original text length {len(req.original_text)} exceeds max {settings.MAX_TEXT_LENGTH}."
        )
        
    # Gather supported entities for analysis once
    supported_by_engine = [
        entity
        for rec in analyzer.registry.get_recognizers(language="en", all_fields=True)
        for entity in rec.supported_entities
    ]
    supported_set = set(supported_by_engine)
    engine_entities = [e for e in VALID_ENTITIES if e in supported_set]
    
    # Analyze original text for all VALID_ENTITIES
    if not engine_entities:
        results = []
    else:
        results = analyzer.analyze(
            text=req.original_text,
            entities=engine_entities,
            language="en",
            score_threshold=settings.MIN_SCORE
        )
    
    resolved_results = resolve_overlaps(results)
    
    # Match strings to trace unredacted occurrences of PII
    matcher = difflib.SequenceMatcher(None, req.original_text, req.redacted_text)
    matching_blocks = matcher.get_matching_blocks()
    
    missed_detections = []
    for d in resolved_results:
        is_missed = False
        for a, b, size in matching_blocks:
            overlap_start = max(d.start, a)
            overlap_end = min(d.end, a + size)
            overlap_size = overlap_end - overlap_start
            # Skip alignment artifacts by enforcing a minimum overlap length
            if overlap_size >= min(3, d.end - d.start):
                is_missed = True
                break
        if is_missed:
            matched_val = req.original_text[d.start:d.end]
            detection = DetectionSchema(
                entity_type=d.entity_type,
                start=d.start,
                end=d.end,
                score=d.score,
                matched_text=matched_val
            )
            missed_detections.append(detection)
            
    return {
        "missed_detections": missed_detections,
        "is_clean": len(missed_detections) == 0,
        "missed_count": len(missed_detections)
    }
