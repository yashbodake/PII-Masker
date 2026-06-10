# Product Requirements Document — PIIMasker

## 1. Overview
PIIMasker is a privacy-first FastAPI service that scans unstructured text for
Personally Identifiable Information (PII) and security-sensitive data, then
redacts detected entities by replacing them with typed placeholders.

**Timeline**: 3 working days
**Audience**: Portfolio demonstration / technical interview showcase
**Primary value**: Show ability to integrate an NLP library (Presidio), extend it
with custom domain-specific recognizers, and wrap it in a production-style API

---

## 2. Goals
- G1: Detect standard PII (name, email, phone, credit card, IP, SSN) using Presidio built-ins
- G2: Detect security-sensitive IT entities via custom recognizers (JWT, AWS keys, DB connection strings, internal paths)
- G3: Detect NBFC/financial identifiers via custom recognizers (PAN, Aadhaar, account numbers)
- G4: Redact all detected entities with typed placeholders in a single pass
- G5: Return a detailed detection report alongside the redacted text
- G6: Support both single text and batch text analysis
- G7: Allow callers to select which entity categories to scan for

## 3. Non-Goals (explicitly out of scope)
- No image redaction (Presidio supports it but out of scope for 3 days)
- No streaming text input
- No persistent storage of redacted results
- No user authentication
- No multi-language support (English only)
- No GUI — API only

---

## 4. User Stories

### US-01: Redact a single text block
As a developer, I want to POST raw text and get back the redacted version
so I can clean data before storing or processing it.

**Acceptance**:
- POST `/redact` accepts `{"text": "...", "entities": [...optional...]}`
- Returns `{"redacted_text": "...", "detections": [...], "stats": {...}}`
- Response time < 500ms for text up to 1000 tokens

### US-02: Analyse without redacting
As a developer, I want to POST text and get only the list of detected entities
(without redacting) so I can inspect what would be redacted before committing.

**Acceptance**:
- POST `/analyze` accepts same request shape as `/redact`
- Returns detections only — no redacted text
- Useful for audit/preview mode

### US-03: Batch redact multiple texts
As a developer, I want to POST an array of texts so I can process a batch
of customer support tickets in one request.

**Acceptance**:
- POST `/redact/batch` accepts array of up to 50 text items
- Returns array of results in same order
- Response time < 5 seconds for 50 items of ~200 words each

### US-04: List supported entities
As a developer, I want to GET the list of all entity types the service can detect
so I know what to filter for.

**Acceptance**:
- GET `/entities` returns grouped list of all supported entity types
- Groups: standard_pii, security, financial_india
- Each entry shows entity type string, description, detection method

### US-05: Health check
As a developer, I want to GET the service health so I can confirm Presidio
and spaCy are loaded before sending real requests.

**Acceptance**:
- GET `/health` returns engine loaded status, spaCy model name, entity count

---

## 5. Functional Requirements

### 5.1 Detection
- FR-1: Use Presidio `AnalyzerEngine` with `en_core_web_lg` spaCy model
- FR-2: Support all entity types listed in `docs/ENTITIES.md`
- FR-3: Custom recognizers must be registered at engine init — not per-request
- FR-4: If `entities` field is omitted in request, scan for ALL supported entities
- FR-5: Each detection must include: entity_type, start, end, score, matched_text (optional, config-controlled)
- FR-6: Minimum confidence score threshold: 0.4 (configurable via `.env`)
- FR-7: Detection must be stateless — same input always produces same output

### 5.2 Redaction
- FR-8: Replace each detected span with `[REDACTED_ENTITY_TYPE]` placeholder
- FR-9: Handle overlapping detections — use highest-confidence detection for the span
- FR-10: Preserve all non-PII text exactly as-is (whitespace, punctuation, newlines)
- FR-11: Redact from right to left by character position to preserve offsets
- FR-12: Return both redacted text and original detections in one response

### 5.3 Custom Recognizers (Day 2 scope)
All custom recognizers must extend `PatternRecognizer` or `EntityRecognizer`:
- FR-13: `JwtTokenRecognizer` — detects JWT tokens (3-part base64 with dots)
- FR-14: `AwsKeyRecognizer` — detects AWS access keys (AKIA... pattern) and secret keys
- FR-15: `DbConnectionStringRecognizer` — detects common DB URLs (postgres://, mysql://, mongodb://)
- FR-16: `InternalPathRecognizer` — detects internal server paths (/etc/, /var/, /home/, /usr/)
- FR-17: `PanCardRecognizer` — detects Indian PAN card numbers ([A-Z]{5}[0-9]{4}[A-Z])
- FR-18: `AadhaarRecognizer` — detects Aadhaar numbers (12-digit, with context words)
- FR-19: `BankAccountRecognizer` — detects Indian bank account numbers (9-18 digits with context)

### 5.4 Verification (Day 3 scope)
- FR-20: POST `/verify` accepts original text + redacted text, returns missed detections
- FR-21: Unit tests must cover all custom recognizers with positive and negative examples
- FR-22: Each test must assert entity_type, matched span, and minimum score

---

## 6. Non-Functional Requirements
- NFR-1: Single text analysis < 500ms (p99) for text up to 1000 tokens
- NFR-2: Batch of 50 texts < 5 seconds
- NFR-3: Server must not crash on empty string, null, or extremely long input
- NFR-4: All endpoints return consistent JSON error shapes
- NFR-5: Code coverage > 75% for `app/recognizers/` and `app/redactor/`

---

## 7. Error Handling Contract
```json
{
  "error": "SHORT_ERROR_CODE",
  "detail": "Human readable explanation",
  "timestamp": "2025-01-01T00:00:00Z"
}
```

| Code | HTTP Status | When |
|---|---|---|
| `TEXT_TOO_LONG` | 413 | Text > 50,000 characters |
| `BATCH_TOO_LARGE` | 413 | > 50 items in batch |
| `INVALID_ENTITY` | 422 | Unknown entity type in filter list |
| `ENGINE_NOT_READY` | 503 | Presidio engine failed to initialise |
| `EMPTY_TEXT` | 422 | Empty string submitted |
