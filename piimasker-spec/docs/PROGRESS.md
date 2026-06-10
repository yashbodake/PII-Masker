# Progress Tracker — PIIMasker

> **AGENT INSTRUCTION**: Update this file as you complete tasks. Change `[ ]` to `[x]`.
> Add notes under tasks if you made a different implementation decision.
> This file is the shared state between all agents and all sessions.

---

## Day 1 — Setup & Built-in Detection
**Goal**: FastAPI server running, Presidio engine initialised, `/analyze` working with built-in entities

### Setup
- [ ] Create `requirements.txt` with pinned versions
- [ ] Create `.env.example` with all config keys
- [ ] Create `app/config.py` using pydantic-settings
- [ ] Create `app/main.py` with FastAPI app, startup event, logging config, router registration
- [ ] Verify server starts: `uvicorn app.main:app --reload --port 8001`
- [ ] Confirm spaCy model installed: `python -c "import spacy; spacy.load('en_core_web_lg')"`

### Engine Layer
- [ ] Create `app/engine/analyzer.py`
  - [ ] `init_engine()` — initialises AnalyzerEngine singleton, called at startup
  - [ ] `get_engine()` — returns singleton, raises RuntimeError if not init'd
- [ ] Create `app/engine/schemas.py`
  - [ ] `AnalyzeRequestSchema` — text, entities (optional), language (optional)
  - [ ] `DetectionSchema` — entity_type, start, end, score, matched_text (optional)
  - [ ] `StatsSchema` — total_detections, entity_counts, processing_ms
- [ ] Create `app/engine/router_analyze.py`
  - [ ] `POST /analyze` — returns detections only (no redaction)
  - [ ] `GET /entities` — returns full entity catalogue
  - [ ] `GET /health` — engine status
- [ ] Create FastAPI `Depends` for engine: `app/engine/dependencies.py`

### Recognizers registry (stub)
- [ ] Create `app/recognizers/registry.py` — `get_all_custom_recognizers()` returns empty list for now

### Tests — Day 1
- [ ] `tests/conftest.py` — TestClient fixture, engine init in test setup
- [ ] `tests/fixtures/sample_texts.py` — dict of sample texts with known PII
- [ ] `tests/test_analyze_route.py`
  - [ ] `/analyze` detects email in sample text
  - [ ] `/analyze` detects PERSON in sample text
  - [ ] `/analyze` with `entities=["EMAIL_ADDRESS"]` returns only email detections
  - [ ] `/analyze` with empty string returns 422
  - [ ] `/analyze` with text > MAX_TEXT_LENGTH returns 413
- [ ] `tests/test_health.py` — health check returns engine_ready=true

### Day 1 Done When:
- `POST /analyze` with `{"text": "email me at rahul@example.com"}` returns a detection with `entity_type: "EMAIL_ADDRESS"`
- `GET /health` returns `{"engine_ready": true}`
- All Day 1 tests pass

---

## Day 2 — Custom Recognizers
**Goal**: All 8 custom recognizers working, registered in engine, detectable via `/analyze`

### Custom Recognizers
- [ ] `app/recognizers/recognizer_jwt.py` — `JwtTokenRecognizer`
  - [ ] Regex matches valid JWT (3-part eyJ... pattern)
  - [ ] Does NOT match plain base64 strings
- [ ] `app/recognizers/recognizer_aws.py`
  - [ ] `AwsKeyRecognizer` — AKIA prefix pattern, score 0.85
  - [ ] `AwsSecretKeyRecognizer` — context-dependent 40-char pattern
- [ ] `app/recognizers/recognizer_db.py` — `DbConnectionStringRecognizer`
  - [ ] Matches postgres://, mysql://, mongodb://, redis://
  - [ ] Matches connection strings with embedded credentials
- [ ] `app/recognizers/recognizer_path.py` — `InternalPathRecognizer`
  - [ ] Matches /etc/, /var/, /home/, /usr/, /root/
  - [ ] Does NOT match /api/ or /static/ paths
- [ ] `app/recognizers/recognizer_india.py`
  - [ ] `PanCardRecognizer` — 5 letters + 4 digits + 1 letter
  - [ ] `AadhaarRecognizer` — 12 digits starting with 2-9, context required
  - [ ] `BankAccountRecognizer` — 9-18 digits with strong context requirement
- [ ] Update `app/recognizers/registry.py` — return all 8 recognizer instances
- [ ] Verify all recognizers registered in engine at startup (check logs)

### Tests — Day 2
- [ ] `tests/test_recognizer_jwt.py`
  - [ ] Valid JWT → detected with score >= 0.85
  - [ ] Plain base64 → NOT detected
- [ ] `tests/test_recognizer_aws.py`
  - [ ] AKIAIOSFODNN7EXAMPLE → detected as AWS_ACCESS_KEY
  - [ ] Wrong prefix → NOT detected
- [ ] `tests/test_recognizer_db.py`
  - [ ] postgres:// URL with password → detected
  - [ ] Plain postgres mention without URL → NOT detected
- [ ] `tests/test_recognizer_path.py`
  - [ ] /etc/passwd → detected
  - [ ] /api/v1/users → NOT detected
- [ ] `tests/test_recognizer_india.py`
  - [ ] ABCDE1234F → PAN_CARD detected
  - [ ] 2345 6789 0123 → AADHAAR detected with context
  - [ ] 12-digit number without context → score < 0.4 (below threshold)

### Day 2 Done When:
- All 8 custom recognizers return correct detections on their positive test cases
- All negative test cases pass (no false positives on obvious non-matches)
- `GET /entities` returns all 18 entity types

---

## Day 3 — Redaction Engine + Verification
**Goal**: `/redact` working, `/verify` working, unit tests complete, README done

### Redaction Layer
- [ ] Create `app/redactor/schemas.py`
  - [ ] `RedactRequestSchema`, `RedactResultSchema`
  - [ ] `BatchRedactRequestSchema`, `BatchRedactResultSchema`
  - [ ] `VerifyRequestSchema`, `VerifyResultSchema`
- [ ] Create `app/redactor/redactor.py`
  - [ ] `build_operator_config(entity_types)` — builds OperatorConfig map
  - [ ] `redact_text(text, detections)` — calls AnonymizerEngine.anonymize()
  - [ ] Handle overlapping entity spans (use highest score)
- [ ] Create `app/redactor/builder.py`
  - [ ] `build_detection_list(results, show_matched)` — converts Presidio results to DetectionSchema list
  - [ ] `build_stats(detections, elapsed_ms)` — builds StatsSchema
- [ ] Create `app/redactor/router_redact.py`
  - [ ] `POST /redact`
  - [ ] `POST /redact/batch`
  - [ ] `POST /verify`

### Tests — Day 3
- [ ] `tests/test_redact_route.py`
  - [ ] Redacted text contains no original PII
  - [ ] Placeholder format is `[REDACTED_ENTITY_TYPE]`
  - [ ] Non-PII text is preserved exactly
  - [ ] Stats counts match detections list length
- [ ] `tests/test_verify_route.py`
  - [ ] Returns `is_clean: true` when text is fully redacted
  - [ ] Returns missed detections when PII remains
- [ ] `tests/test_batch_redact.py`
  - [ ] 50 items processed correctly
  - [ ] 51 items returns 413
  - [ ] Results in same order as input

### Polish
- [ ] Create `data/test_samples/` with 3 demo text files:
  - [ ] `customer_ticket.txt` — a fake support ticket with name, email, phone, PAN
  - [ ] `system_log.txt` — a fake log snippet with IP, JWT, server path
  - [ ] `db_config_leak.txt` — a fake config file with DB connection string and AWS key
- [ ] Update `README.md` — setup, demo curl commands, endpoint table
- [ ] Verify full demo flow: start server → POST to /redact → see all PII replaced

### Day 3 Done When:
- `POST /redact` returns fully redacted text with correct placeholders
- `POST /verify` catches missed PII
- All tests pass with coverage > 75% on `app/recognizers/` and `app/redactor/`
- README has complete demo instructions

---

## Implementation Notes
> Add notes here as you go

- (empty — fill in as you build)

---

## Final Checklist
- [ ] All Day 1, 2, 3 tasks checked off
- [ ] `pytest tests/ -v` passes with 0 failures
- [ ] Server starts cleanly from fresh clone
- [ ] `POST /redact` demo works end-to-end
- [ ] No real PII committed to fixtures
- [ ] README complete
