# PIIMasker — Automated PII Masking & Sensitive Data Redaction API

PIIMasker is a privacy-first FastAPI service that scans unstructured text for Personally Identifiable Information (PII) and security-sensitive data, and redacts detected entities by replacing them with typed, descriptive placeholders.

## Features

- **Standard PII Detection**: Detects names, email addresses, phone numbers, credit cards, IP addresses, US SSNs, locations, date/times, URLs, and IBAN codes.
- **Security & IT Entities**: Detects JSON Web Tokens (JWT), AWS Access Key IDs, AWS Secret Keys, Database Connection Strings, and Internal Server Unix Paths using custom pattern recognizers.
- **Financial/India-Specific Identifiers**: Detects PAN Card Numbers, Aadhaar Numbers, and Bank Account Numbers with context-aware boosting.
- **Single Pass Redaction**: Cleanses text and returns the redacted output alongside detailed detection metrics in a single API call.
- **Batch Redaction**: Processes multiple text items in a single request (up to 50 items) with index-preserving responses.
- **Redaction Verification**: Verifies and audits redacted texts against the original inputs to ensure no PII was missed.

---

## Getting Started

### Prerequisites

- Python 3.11+
- virtualenv or pyenv

### Installation

1. Clone the repository and navigate to the project directory:
   ```bash
   cd PIIMasker
   ```

2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

3. Install requirements and download the large spaCy English language model:
   ```bash
   pip install -r requirements.txt
   python -m spacy download en_core_web_lg
   ```

4. Create your `.env` file from the example template:
   ```bash
   cp .env.example .env
   ```

---

## Running the Application

Start the local development server using Uvicorn:
```bash
uvicorn app.main:app --reload --port 8001
```

The API will be available at `http://localhost:8001`.
- **Swagger Documentation**: `http://localhost:8001/docs`
- **ReDoc Documentation**: `http://localhost:8001/redoc`

To run the unit tests:
```bash
PYTHONPATH=. pytest tests/ -v
```

---

## API Endpoints Reference

### 1. Analyze Text (No Redaction)
**`POST /analyze`**
Analyzes a block of text and returns a list of detected PII.

```bash
curl -X POST http://localhost:8001/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Call Rahul at 9876543210. Email is rahul@nbfc-loans.in.",
    "entities": ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER"]
  }'
```

### 2. Redact Text
**`POST /redact`**
Redacts detected PII inside the text, replacing them with `[REDACTED_ENTITY_TYPE]` placeholders.

```bash
curl -X POST http://localhost:8001/redact \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Call Rahul at 9876543210. Email is rahul@nbfc-loans.in.",
    "entities": ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER"]
  }'
```

*Response:*
```json
{
  "redacted_text": "Call [REDACTED_PERSON] at [REDACTED_PHONE_NUMBER]. Email is [REDACTED_EMAIL_ADDRESS].",
  "detections": [
    {
      "entity_type": "PERSON",
      "start": 5,
      "end": 10,
      "score": 0.85
    },
    {
      "entity_type": "PHONE_NUMBER",
      "start": 14,
      "end": 24,
      "score": 0.75
    },
    {
      "entity_type": "EMAIL_ADDRESS",
      "start": 35,
      "end": 54,
      "score": 1.0
    }
  ],
  "stats": {
    "total_detections": 3,
    "entity_counts": {
      "PERSON": 1,
      "PHONE_NUMBER": 1,
      "EMAIL_ADDRESS": 1
    },
    "processing_ms": 78
  }
}
```

### 3. Batch Redaction
**`POST /redact/batch`**
Processes up to 50 text items in a single request.

```bash
curl -X POST http://localhost:8001/redact/batch \
  -H "Content-Type: application/json" \
  -d '{
    "items": [
      {"text": "Call John at 9876543210", "entities": null},
      {"text": "Token: eyJhbGci...signature", "entities": ["JWT_TOKEN"]}
    ]
  }'
```

### 4. Verification Check
**`POST /verify`**
Verifies whether any PII from the original text was missed in the redacted text.

```bash
curl -X POST http://localhost:8001/verify \
  -H "Content-Type: application/json" \
  -d '{
    "original_text": "My email is rahul@example.com and phone is 9876543210",
    "redacted_text": "My email is [REDACTED_EMAIL_ADDRESS] and phone is 9876543210"
  }'
```

*Response:*
```json
{
  "missed_detections": [
    {
      "entity_type": "PHONE_NUMBER",
      "start": 42,
      "end": 52,
      "score": 0.75,
      "matched_text": "9876543210"
    }
  ],
  "is_clean": false,
  "missed_count": 1
}
```

### 5. Health Check & Catalog
- **`GET /health`**: Liveness status, uptime, spaCy model verification, and total active recognizers.
- **`GET /entities`**: Lists all 18 supported entity catalog items, their descriptions, and matching methods.

---

## Entity Catalogue

| Group | Entity Type | Matching Method |
|---|---|---|
| **Standard PII** | `PERSON`, `EMAIL_ADDRESS`, `PHONE_NUMBER`, `CREDIT_CARD`, `IP_ADDRESS`, `US_SSN`, `LOCATION`, `DATE_TIME`, `URL`, `IBAN_CODE` | spaCy NER & Presidio regex patterns |
| **Security & IT** | `JWT_TOKEN`, `AWS_ACCESS_KEY`, `AWS_SECRET_KEY`, `DB_CONNECTION_STRING`, `INTERNAL_SERVER_PATH` | Custom pattern recognizers (regex + context) |
| **Financial (India)** | `PAN_CARD`, `AADHAAR_NUMBER`, `BANK_ACCOUNT_NUMBER` | Custom pattern recognizers (regex + Luhn/context) |
