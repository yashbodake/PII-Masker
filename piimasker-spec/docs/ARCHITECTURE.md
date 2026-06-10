# Architecture — PIIMasker

## 1. High-Level Data Flow

```
Raw Text Input
      │
      ▼
┌─────────────────────┐
│   Validation Layer  │  app/engine/schemas.py
│   (Pydantic v2)     │  Length check, empty check, entity filter validation
└──────────┬──────────┘
           │  AnalyzeRequestSchema
           ▼
┌─────────────────────┐
│   Analyzer Engine   │  app/engine/analyzer.py
│   (Presidio)        │  AnalyzerEngine singleton — all recognizers registered
└──────────┬──────────┘
           │  List[RecognizerResult]  (entity_type, start, end, score)
           ▼
┌─────────────────────┐
│   Redaction Engine  │  app/redactor/redactor.py
│   (Presidio Anon.)  │  AnonymizerEngine — replace spans with placeholders
└──────────┬──────────┘
           │  EngineResult (redacted text + operator results)
           ▼
┌─────────────────────┐
│   Response Builder  │  app/redactor/builder.py
│                     │  Assembles DetectionSchema list + stats
└─────────────────────┘
           │
           ▼
       API Response
```

## 2. Module Breakdown

### `app/main.py`
- Creates FastAPI app instance
- Registers all routers
- Initialises Presidio engine on startup (`@app.on_event("startup")`)
- Configures logging

### `app/engine/`
| File | Responsibility |
|---|---|
| `analyzer.py` | Creates and holds the `AnalyzerEngine` singleton. Registers all custom recognizers. |
| `schemas.py` | Pydantic schemas: `AnalyzeRequestSchema`, `DetectionSchema`, `StatsSchema` |
| `router_analyze.py` | FastAPI router: `POST /analyze`, `GET /entities`, `GET /health` |

### `app/recognizers/`
One file per recognizer group. All extend `PatternRecognizer` from Presidio.

| File | Classes | Entities |
|---|---|---|
| `recognizer_jwt.py` | `JwtTokenRecognizer` | `JWT_TOKEN` |
| `recognizer_aws.py` | `AwsKeyRecognizer`, `AwsSecretKeyRecognizer` | `AWS_ACCESS_KEY`, `AWS_SECRET_KEY` |
| `recognizer_db.py` | `DbConnectionStringRecognizer` | `DB_CONNECTION_STRING` |
| `recognizer_path.py` | `InternalPathRecognizer` | `INTERNAL_SERVER_PATH` |
| `recognizer_india.py` | `PanCardRecognizer`, `AadhaarRecognizer`, `BankAccountRecognizer` | `PAN_CARD`, `AADHAAR_NUMBER`, `BANK_ACCOUNT_NUMBER` |
| `registry.py` | `get_all_custom_recognizers()` | Returns list of all custom recognizer instances |

### `app/redactor/`
| File | Responsibility |
|---|---|
| `redactor.py` | Wraps `AnonymizerEngine`. Builds `OperatorConfig` map. Calls `anonymize()`. |
| `builder.py` | Converts raw Presidio results to `DetectionSchema` + `StatsSchema` |
| `router_redact.py` | FastAPI router: `POST /redact`, `POST /redact/batch`, `POST /verify` |
| `schemas.py` | `RedactRequestSchema`, `RedactResultSchema`, `BatchRedactResultSchema`, `VerifyResultSchema` |

### `app/config.py`
- Reads `.env` via `pydantic-settings`
- Exposes: `MIN_SCORE`, `MAX_TEXT_LENGTH`, `MAX_BATCH_SIZE`, `SHOW_MATCHED_TEXT`, `LOG_LEVEL`

---

## 3. Presidio Engine Singleton

```python
# app/engine/analyzer.py
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from app.recognizers.registry import get_all_custom_recognizers
import logging

logger = logging.getLogger(__name__)
_engine: AnalyzerEngine | None = None

def get_engine() -> AnalyzerEngine:
    """Return the singleton AnalyzerEngine. Raises if not initialised."""
    if _engine is None:
        raise RuntimeError("Analyzer engine not initialised. Call init_engine() first.")
    return _engine

def init_engine() -> None:
    """Initialise Presidio AnalyzerEngine with all built-in and custom recognizers.
    Called once at FastAPI startup. Never call from request handlers.
    """
    global _engine
    registry = RecognizerRegistry()
    registry.load_predefined_recognizers()
    for recognizer in get_all_custom_recognizers():
        registry.add_recognizer(recognizer)
        logger.info(f"Registered recognizer: {recognizer.__class__.__name__}")
    _engine = AnalyzerEngine(registry=registry)
    logger.info("Presidio AnalyzerEngine initialised")
```

---

## 4. Custom Recognizer Pattern

All custom recognizers follow this exact pattern — do not deviate:

```python
# app/recognizers/recognizer_jwt.py
from presidio_analyzer import PatternRecognizer, Pattern

class JwtTokenRecognizer(PatternRecognizer):
    """Detects JWT tokens by their three-part base64url structure."""

    PATTERNS = [
        Pattern(
            name="jwt_token",
            regex=r'\beyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b',
            score=0.9,
        )
    ]
    CONTEXT = ["token", "jwt", "bearer", "authorization", "auth"]

    def __init__(self):
        super().__init__(
            supported_entity="JWT_TOKEN",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
```

Key points:
- `supported_entity` must exactly match the entity type string in `docs/ENTITIES.md`
- `CONTEXT` words boost confidence when found near the match — always add them
- `score` is the base confidence before context boosting
- Class name must end with `Recognizer`

---

## 5. Redaction Operator Config

```python
# app/redactor/redactor.py
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

def build_operator_config(entity_types: list[str]) -> dict[str, OperatorConfig]:
    """Build redaction operator map — one entry per entity type."""
    return {
        entity_type: OperatorConfig(
            "replace",
            {"new_value": f"[REDACTED_{entity_type}]"}
        )
        for entity_type in entity_types
    }
```

---

## 6. State Management

PIIMasker holds one piece of mutable state:
- **Analyzer engine** — module-level singleton in `app/engine/analyzer.py`

It holds zero session state — every request is fully stateless.
The engine is read-only after init, so no thread safety concerns.

---

## 7. Configuration via .env
```env
MIN_SCORE=0.4
MAX_TEXT_LENGTH=50000
MAX_BATCH_SIZE=50
SHOW_MATCHED_TEXT=false
LOG_LEVEL=INFO
```

`SHOW_MATCHED_TEXT`: when `true`, detection results include the actual matched
text alongside the entity type and position. Set `false` in production to avoid
logging PII in response bodies.

---

## 8. Key Design Decisions
| Decision | Rationale |
|---|---|
| Presidio over raw regex | Handles overlapping entities, confidence scoring, context boosting — production grade |
| `en_core_web_lg` over `sm` | Large model has significantly better NER for PERSON/LOCATION/ORG |
| `PatternRecognizer` for custom | Simpler than `EntityRecognizer` — regex + context is enough for all our custom entities |
| Stateless API | No session state = horizontally scalable, easier to test |
| Separate analyze + redact | Lets callers preview detections before committing to redaction |
| India-specific entities | Direct connection to Yash's NBFC work — differentiates from generic demos |
