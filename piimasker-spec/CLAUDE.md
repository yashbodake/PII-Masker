# PIIMasker — Automated PII Masking & Sensitive Data Redaction API
> **AGENT INSTRUCTION**: Read this entire file before writing any code. This is the
> shared memory for all agents. Every decision here is final unless explicitly changed
> in a session and then written back to this file.

## What This Project Is
A 3-day FastAPI service that:
1. Accepts raw unstructured text (customer tickets, emails, database dumps)
2. Detects PII and security-sensitive entities using Microsoft Presidio + custom recognizers
3. Redacts detected entities by replacing them with typed placeholders (e.g. [REDACTED_EMAIL])
4. Returns both the redacted text and a detailed detection report

**Portfolio angle**: Standard Presidio handles generic PII (name, email, phone).
This project extends it with custom recognizers for IT/security entities:
JWT tokens, database connection strings, AWS keys, internal server paths,
and NBFC/financial identifiers — connecting directly to Yash's production work on Yaani/Sethu360.

**It is NOT**: a cloud data pipeline, a streaming redaction service, a UI tool,
or a compliance certification product. It is a portfolio/demo project.

## Project Root Layout
```
piimasker/
├── CLAUDE.md                  ← you are here (agent memory root)
├── AGENTS.md                  ← cross-tool agent compatibility
├── .claude/
│   └── rules/
│       ├── api.md             ← FastAPI conventions
│       ├── presidio.md        ← Presidio-specific patterns
│       └── testing.md         ← test conventions
├── docs/
│   ├── PRD.md                 ← full product requirements
│   ├── ARCHITECTURE.md        ← system design & data flow
│   ├── ENTITIES.md            ← full entity catalogue (built-in + custom)
│   ├── API_SPEC.md            ← all endpoint contracts
│   └── PROGRESS.md            ← day-by-day task tracker
├── tests/
│   ├── fixtures/              ← sample text files for testing
│   └── ...                    ← test files mirror app/ structure
├── app/
│   ├── main.py                ← FastAPI app entry point
│   ├── engine/                ← Day 1: Presidio engine setup & built-in entities
│   ├── recognizers/           ← Day 2: all custom recognizer classes
│   └── redactor/              ← Day 3: redaction engine + verification
├── data/
│   └── test_samples/          ← mock text samples for demo/testing
├── requirements.txt
├── .env.example
└── README.md
```

## Tech Stack (locked — do not change without updating this file)
| Layer | Library | Version |
|---|---|---|
| API | fastapi | 0.115.x |
| Server | uvicorn[standard] | 0.30.x |
| PII Detection | presidio-analyzer | 2.2.x |
| PII Redaction | presidio-anonymizer | 2.2.x |
| NLP Engine | spacy | 3.7.x |
| spaCy Model | en_core_web_lg | 3.7.x |
| Validation | pydantic | v2 |
| Testing | pytest + httpx | latest |

> **CRITICAL**: After `pip install presidio-analyzer`, you must run:
> `python -m spacy download en_core_web_lg`
> Without this the AnalyzerEngine will fail to initialise.

## Naming Conventions
- Files: `snake_case.py`
- Classes: `PascalCase`
- Recognizer classes: suffix with `Recognizer` (e.g. `JwtTokenRecognizer`)
- Entity type strings: `UPPER_SNAKE_CASE` (e.g. `"JWT_TOKEN"`)
- FastAPI routers: prefix with `router_` (e.g. `router_analyze.py`)
- Pydantic models: suffix with `Schema` (e.g. `AnalyzeRequestSchema`)

## Code Style Rules
- Line length: 88 characters (black formatter)
- Imports: stdlib → third-party → local (isort)
- All functions must have type hints
- No bare `except:` — always catch specific exceptions
- No `print()` — use Python `logging` module
- Every public function needs a one-line docstring minimum

## Key Architecture Decisions (do not override)
- Presidio `AnalyzerEngine` is a module-level singleton — initialised once at startup
- Custom recognizers are registered at engine init time, not per-request
- Redaction uses `OperatorConfig("replace", {"new_value": "[REDACTED_ENTITY_TYPE]"})`
- Entity type strings must match exactly between analyzer output and anonymizer config
- spaCy model is `en_core_web_lg` — do NOT use `en_core_web_sm` (lower NER accuracy)

## Git Workflow
- Branch: `day1/feature-name`, `day2/feature-name`, `day3/feature-name`
- Commit format: `feat(engine): add presidio analyzer singleton`
- Never commit `.env`
- Never commit test samples containing real PII

## Commands (run from project root)
```bash
# Install
pip install -r requirements.txt
python -m spacy download en_core_web_lg

# Run dev server
uvicorn app.main:app --reload --port 8001

# Run tests
pytest tests/ -v

# Format
black app/ tests/ && isort app/ tests/
```

## Boundaries
**Always**: follow naming conventions, add type hints, use logging, keep entity strings UPPER_SNAKE_CASE
**Ask first**: add a new entity type, change the spaCy model, change redaction placeholder format
**Never**: initialise AnalyzerEngine inside a request handler, hardcode regex without a comment explaining it, skip the spaCy model download step

## Cross-References
- Requirements → `docs/PRD.md`
- Architecture → `docs/ARCHITECTURE.md`
- Entity catalogue → `docs/ENTITIES.md`
- API contracts → `docs/API_SPEC.md`
- Daily tasks → `docs/PROGRESS.md`
