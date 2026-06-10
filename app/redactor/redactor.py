import logging
from typing import List, Dict
from presidio_analyzer import RecognizerResult
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

logger = logging.getLogger(__name__)

# Initialize AnonymizerEngine singleton
_anonymizer = AnonymizerEngine()

def get_anonymizer() -> AnonymizerEngine:
    """Return the anonymizer engine instance."""
    return _anonymizer

def build_operator_config(entity_types: List[str]) -> Dict[str, OperatorConfig]:
    """Build redaction operator map — one entry per entity type."""
    return {
        entity_type: OperatorConfig(
            "replace",
            {"new_value": f"[REDACTED_{entity_type}]"}
        )
        for entity_type in entity_types
    }

def resolve_overlaps(detections: List[RecognizerResult]) -> List[RecognizerResult]:
    """Resolve overlapping entity spans by keeping the highest scoring detection.
    
    If scores are equal, keeps the longer span.
    """
    if not detections:
        return []
        
    # Sort by score descending, then by length descending
    sorted_detections = sorted(
        detections,
        key=lambda d: (d.score, d.end - d.start),
        reverse=True
    )
    
    accepted: List[RecognizerResult] = []
    for d in sorted_detections:
        overlaps = False
        for acc in accepted:
            # Check overlap: max(start1, start2) < min(end1, end2)
            if max(d.start, acc.start) < min(d.end, acc.end):
                overlaps = True
                break
        if not overlaps:
            accepted.append(d)
            
    # Sort by start index ascending for anonymizer consistency
    return sorted(accepted, key=lambda d: d.start)

def redact_text(text: str, detections: List[RecognizerResult], entity_types: List[str]) -> str:
    """Redact text by replacing detected entities with placeholders.
    
    Overlapping spans should be resolved before calling this function.
    """
    operators = build_operator_config(entity_types)
    
    try:
        result = _anonymizer.anonymize(
            text=text,
            analyzer_results=detections,
            operators=operators
        )
        return result.text
    except Exception as e:
        logger.error(f"Error during text anonymization: {e}")
        raise
