# PIIMasker — PII Masking & Sensitive Data Redaction API

A FastAPI service that detects and redacts PII and security-sensitive data
from unstructured text using Microsoft Presidio + 8 custom recognizers
covering JWT tokens, AWS keys, database connection strings, and India-specific
financial identifiers (PAN, Aadhaar, bank account numbers).

## Quick Start

```bash
# 1. Clone and install
git clone <repo>
cd piimasker
pip install -r requirements.txt
python -m spacy download en_core_web_lg   # REQUIRED — don't skip this

# 2. Start the server
cp .env.example .env
uvicorn app.main:app --reload --port 8001

# 3. Redact some text
curl -X POST http://localhost:8001/redact \
  -H "Content-Type: application/json" \
  -d '{"text": "Hi, I am Rahul Sharma. Email: rahul@example.com. PAN: ABCDE1234F."}'

# 4. See all supported entity types
curl http://localhost:8001/entities

# 5. Check health
curl http://localhost:8001/health
```

## Tech Stack
- **FastAPI 0.115** — API framework
- **Microsoft Presidio 2.2** — PII detection and anonymization engine
- **spaCy en_core_web_lg** — NLP model for NER (PERSON, LOCATION, etc.)
- **Pydantic v2** — request/response validation

## API Endpoints
| Method | Path | Description |
|---|---|---|
| POST | `/analyze` | Detect PII without redacting (preview mode) |
| POST | `/redact` | Detect and redact PII in one pass |
| POST | `/redact/batch` | Redact up to 50 texts in one request |
| POST | `/verify` | Check a redacted text for missed PII |
| GET | `/entities` | List all 18 supported entity types |
| GET | `/health` | Engine status and liveness check |

Full API docs: `http://localhost:8001/docs`

## Supported Entities

**Standard PII** (Presidio built-in): PERSON, EMAIL_ADDRESS, PHONE_NUMBER,
CREDIT_CARD, IP_ADDRESS, US_SSN, LOCATION, DATE_TIME, URL, IBAN_CODE

**Security / IT** (custom): JWT_TOKEN, AWS_ACCESS_KEY, AWS_SECRET_KEY,
DB_CONNECTION_STRING, INTERNAL_SERVER_PATH

**India Financial** (custom): PAN_CARD, AADHAAR_NUMBER, BANK_ACCOUNT_NUMBER

## Running Tests
```bash
pytest tests/ -v
pytest --cov=app tests/ --cov-report=term-missing
```

## For AI Agents
Start with `CLAUDE.md` (root), then `docs/PROGRESS.md` to see what is done.
Full spec in `docs/PRD.md`, `docs/ARCHITECTURE.md`, `docs/ENTITIES.md`, `docs/API_SPEC.md`.
Presidio-specific patterns in `.claude/rules/presidio.md`.
