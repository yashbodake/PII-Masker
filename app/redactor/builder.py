from typing import List, Dict
from presidio_analyzer import RecognizerResult
from app.engine.schemas import DetectionSchema, StatsSchema

def build_detection_list(
    results: List[RecognizerResult],
    text: str,
    show_matched: bool = False
) -> List[DetectionSchema]:
    """Convert Presidio RecognizerResult list to DetectionSchema list.
    
    Extracts matched text if show_matched is True.
    """
    detections = []
    for result in results:
        detection = DetectionSchema(
            entity_type=result.entity_type,
            start=result.start,
            end=result.end,
            score=result.score,
            matched_text=text[result.start:result.end] if show_matched else None
        )
        detections.append(detection)
    return detections

def build_stats(
    detections: List[DetectionSchema],
    elapsed_ms: int
) -> StatsSchema:
    """Build StatsSchema from detections list and elapsed time."""
    entity_counts: Dict[str, int] = {}
    for d in detections:
        entity_counts[d.entity_type] = entity_counts.get(d.entity_type, 0) + 1
        
    return StatsSchema(
        total_detections=len(detections),
        entity_counts=entity_counts,
        processing_ms=elapsed_ms
    )
