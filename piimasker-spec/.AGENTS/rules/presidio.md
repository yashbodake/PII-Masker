# Presidio Conventions — PIIMasker

> Loaded when working in `app/engine/` or `app/recognizers/`.

## AnalyzerEngine Rules
- ALWAYS a module-level singleton — NEVER instantiate inside a request handler
- Init happens once in `app.on_event("startup")` via `init_engine()`
- If `init_engine()` hasn't been called, `get_engine()` raises RuntimeError
- Engine is read-only after init — thread-safe for concurrent reads

```python
# CORRECT — singleton pattern
_engine: AnalyzerEngine | None = None

def get_engine() -> AnalyzerEngine:
    if _engine is None:
        raise RuntimeError("Engine not initialised")
    return _engine

# WRONG — never do this in a route handler
@router.post("/analyze")
async def analyze(req: AnalyzeRequestSchema):
    engine = AnalyzerEngine()  # BAD — creates new engine every request, extremely slow
```

## PatternRecognizer Pattern
Every custom recognizer follows this exact structure:

```python
from presidio_analyzer import PatternRecognizer, Pattern

class MyRecognizer(PatternRecognizer):
    """One-line docstring describing what this detects."""

    PATTERNS = [
        Pattern(name="my_entity_primary", regex=r'...', score=0.85),
        Pattern(name="my_entity_secondary", regex=r'...', score=0.6),  # optional fallback
    ]
    CONTEXT = ["context", "word", "near", "match"]  # words that boost confidence

    def __init__(self):
        super().__init__(
            supported_entity="MY_ENTITY_TYPE",  # must match ENTITIES.md exactly
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
```

## Registering Recognizers
Add all recognizers in `app/recognizers/registry.py`:
```python
from app.recognizers.recognizer_jwt import JwtTokenRecognizer
# ... other imports

def get_all_custom_recognizers() -> list:
    """Return a list of all custom recognizer instances for registration."""
    return [
        JwtTokenRecognizer(),
        AwsKeyRecognizer(),
        # ...
    ]
```

Then in `init_engine()`:
```python
for recognizer in get_all_custom_recognizers():
    registry.add_recognizer(recognizer)
```

## Calling the Analyzer
```python
results = engine.analyze(
    text=text,
    entities=entities or None,  # None = all entities
    language="en",
    score_threshold=settings.MIN_SCORE,
)
```

## Calling the Anonymizer
```python
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig, RecognizerResult

anonymizer = AnonymizerEngine()

operators = {
    entity_type: OperatorConfig("replace", {"new_value": f"[REDACTED_{entity_type}]"})
    for entity_type in detected_entity_types
}

result = anonymizer.anonymize(
    text=text,
    analyzer_results=recognizer_results,
    operators=operators,
)
redacted_text = result.text
```

## Common Pitfalls
1. **spaCy model not downloaded** — most common setup failure. Always run `python -m spacy download en_core_web_lg` before starting the server. The health endpoint catches this.
2. **Entity type string mismatch** — `supported_entity="jwt_token"` won't match a filter for `"JWT_TOKEN"`. Always UPPER_SNAKE_CASE.
3. **Context words not helping** — context words only boost confidence, they don't filter. A zero-context match still fires at base score.
4. **Overlapping detections** — Presidio handles this in the anonymizer, but only if the operator map covers all entity types in the results. Always build the operator map from the actual results, not a hardcoded list.
5. **AnonymizerEngine re-creation** — unlike AnalyzerEngine, AnonymizerEngine is lightweight and stateless. It's fine to create it per-request or once at startup. Either is acceptable.
