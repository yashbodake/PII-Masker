# Progress Tracker — PIIMasker

> **AGENT INSTRUCTION**: Update this file as you complete tasks. Change `[ ]` to `[x]`.
> Add notes under tasks if you made a different implementation decision.
> This file is the shared state between all agents and all sessions.

---

## Day 1 — Setup & Built-in Detection
**Goal**: FastAPI server running, Presidio engine initialised, `/analyze` working with built-in entities

### Setup
- [x] Create `requirements.txt` with pinned versions
- [x] Create `.env.example` with all config keys
- [x] Create `app/config.py` using pydantic-settings
- [x] Create `app/main.py` with FastAPI app, startup event, logging config, router registration
- [x] Verify server starts: `uvicorn app.main:app --reload --port 8001`
- [x] Confirm spaCy model installed: `python -c "import spacy; spacy.load('en_core_web_lg')"`

### Engine Layer
- [x] Create `app/engine/analyzer.py`
  - [x] `init_engine()` — initialises AnalyzerEngine singleton, called at startup
  - [x] `get_engine()` — returns singleton, raises RuntimeError if not init'd
- [x] Create `app/engine/schemas.py`
  - [x] `AnalyzeRequestSchema` — text, entities (optional), language (optional)
  - [x] `DetectionSchema` — entity_type, start, end, score, matched_text (optional)
  - [x] `StatsSchema` — total_detections, entity_counts, processing_ms
- [x] Create `app/engine/router_analyze.py`
  - [x] `POST /analyze` — returns detections only (no redaction)
  - [x] `GET /entities` — returns full entity catalogue
  - [x] `GET /health` — engine status
- [x] Create FastAPI `Depends` for engine: `app/engine/dependencies.py`

### Recognizers registry (stub)
- [x] Create `app/recognizers/registry.py` — `get_all_custom_recognizers()` returns empty list for now

### Tests — Day 1
- [x] `tests/conftest.py` — TestClient fixture, engine init in test setup
- [x] `tests/fixtures/sample_texts.py` — dict of sample texts with known PII
- [x] `tests/test_analyze_route.py`
  - [x] `/analyze` detects email in sample text
  - [x] `/analyze` detects PERSON in sample text
  - [x] `/analyze` with `entities=["EMAIL_ADDRESS"]` returns only email detections
  - [x] `/analyze` with empty string returns 422
  - [x] `/analyze` with text > MAX_TEXT_LENGTH returns 413
- [x] `tests/test_health.py` — health check returns engine_ready=true

### Day 1 Done When:
- [x] `POST /analyze` with `{"text": "email me at rahul@example.com"}` returns a detection with `entity_type: "EMAIL_ADDRESS"`
- [x] `GET /health` returns `{"engine_ready": true}`
- [x] All Day 1 tests pass

---

## Day 2 — Custom Recognizers
**Goal**: All 8 custom recognizers working, registered in engine, detectable via `/analyze`

### Custom Recognizers
- [x] `app/recognizers/recognizer_jwt.py` — `JwtTokenRecognizer`
  - [x] Regex matches valid JWT (3-part eyJ... pattern)
  - [x] Does NOT match plain base64 strings
- [x] `app/recognizers/recognizer_aws.py`
  - [x] `AwsKeyRecognizer` — AKIA prefix pattern, score 0.85
  - [x] `AwsSecretKeyRecognizer` — context-dependent 40-char pattern
- [x] `app/recognizers/recognizer_db.py` — `DbConnectionStringRecognizer`
  - [x] Matches postgres://, mysql://, mongodb://, redis://
  - [x] Matches connection strings with embedded credentials
- [x] `app/recognizers/recognizer_path.py` — `InternalPathRecognizer`
  - [x] Matches /etc/, /var/, /home/, /usr/, /root/
  - [x] Does NOT match /api/ or /static/ paths
- [x] `app/recognizers/recognizer_india.py`
  - [x] `PanCardRecognizer` — 5 letters + 4 digits + 1 letter
  - [x] `AadhaarRecognizer` — 12 digits starting with 2-9, context required
  - [x] `BankAccountRecognizer` — 9-18 digits with strong context requirement
- [x] Update `app/recognizers/registry.py` — return all 8 recognizer instances
- [x] Verify all recognizers registered in engine at startup (check logs)

### Tests — Day 2
- [x] `tests/test_recognizer_jwt.py`
  - [x] Valid JWT → detected with score >= 0.85
  - [x] Plain base64 → NOT detected
- [x] `tests/test_recognizer_aws.py`
  - [x] AKIAIOSFODNN7EXAMPLE → detected as AWS_ACCESS_KEY
  - [x] Wrong prefix → NOT detected
- [x] `tests/test_recognizer_db.py`
  - [x] postgres:// URL with password → detected
  - [x] Plain postgres mention without URL → NOT detected
- [x] `tests/test_recognizer_path.py`
  - [x] /etc/passwd → detected
  - [x] /api/v1/users → NOT detected
- [x] `tests/test_recognizer_india.py`
  - [x] ABCDE1234F → PAN_CARD detected
  - [x] 2345 6789 0123 → AADHAAR detected with context
  - [x] 12-digit number without context → score < 0.4 (below threshold)

### Day 2 Done When:
- [x] All 8 custom recognizers return correct detections on their positive test cases
- [x] All negative test cases pass (no false positives on obvious non-matches)
- [x] `GET /entities` returns all 18 entity types

---

## Day 3 — Redaction Engine + Verification
**Goal**: `/redact` working, `/verify` working, unit tests complete, README done

### Redaction Layer
- [x] Create `app/redactor/schemas.py`
  - [x] `RedactRequestSchema`, `RedactResultSchema`
  - [x] `BatchRedactRequestSchema`, `BatchRedactResultSchema`
  - [x] `VerifyRequestSchema`, `VerifyResultSchema`
- [x] Create `app/redactor/redactor.py`
  - [x] `build_operator_config(entity_types)` — builds OperatorConfig map
  - [x] `redact_text(text, detections)` — calls AnonymizerEngine.anonymize()
  - [x] Handle overlapping entity spans (use highest score)
- [x] Create `app/redactor/builder.py`
  - [x] `build_detection_list(results, show_matched)` — converts Presidio results to DetectionSchema list
  - [x] `build_stats(detections, elapsed_ms)` — builds StatsSchema
- [x] Create `app/redactor/router_redact.py`
  - [x] `POST /redact`
  - [x] `POST /redact/batch`
  - [x] `POST /verify`

### Tests — Day 3
- [x] `tests/test_redact_route.py`
  - [x] Redacted text contains no original PII
  - [x] Placeholder format is `[REDACTED_ENTITY_TYPE]`
  - [x] Non-PII text is preserved exactly
  - [x] Stats counts match detections list length
- [x] `tests/test_verify_route.py`
  - [x] Returns `is_clean: true` when text is fully redacted
  - [x] Returns missed detections when PII remains
- [x] `tests/test_batch_redact.py`
  - [x] 50 items processed correctly
  - [x] 51 items returns 413
  - [x] Results in same order as input

### Polish
- [x] Create `data/test_samples/` with 3 demo text files:
  - [x] `customer_ticket.txt` — a fake support ticket with name, email, phone, PAN
  - [x] `system_log.txt` — a fake log snippet with IP, JWT, server path
  - [x] `db_config_leak.txt` — a fake config file with DB connection string and AWS key
- [x] Update `README.md` — setup, demo curl commands, endpoint table
- [x] Verify full demo flow: start server → POST to /redact → see all PII replaced

### Day 3 Done When:
- [x] `POST /redact` returns fully redacted text with correct placeholders
- [x] `POST /verify` catches missed PII
- [x] All tests pass with coverage > 75% on `app/recognizers/` and `app/redactor/`
- [x] README has complete demo instructions

---

## Implementation Notes
> Add notes here as you go

- Built context-aware and robust SequenceMatcher verification in `/verify` with size thresholds to ignore layout alignment false matches.
- Restricted scanner defaults to specified catalog entities preventing leakage of Presidio non-configured internal entities (e.g. UK_NHS).

---

## Final Checklist
- [x] All Day 1, 2, 3 tasks checked off
- [x] `pytest tests/ -v` passes with 0 failures
- [x] Server starts cleanly from fresh clone
- [x] `POST /redact` demo works end-to-end
- [x] No real PII committed to fixtures
- [x] README complete
