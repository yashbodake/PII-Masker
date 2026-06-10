# API Specification — PIIMasker

Base URL (local dev): `http://localhost:8001`
All bodies: `application/json`
All timestamps: UTC ISO-8601

---

## POST `/analyze`
Detect PII without redacting. Preview mode.

**Request**:
```json
{
  "text": "Hi, my name is Rahul Sharma and my email is rahul@example.com. My PAN is ABCDE1234F.",
  "entities": ["PERSON", "EMAIL_ADDRESS", "PAN_CARD"],
  "language": "en"
}
```
`entities` — optional. Omit to scan all supported entity types.
`language` — optional, default `"en"`.

**Success — 200**:
```json
{
  "detections": [
    {
      "entity_type": "PERSON",
      "start": 15,
      "end": 27,
      "score": 0.85,
      "matched_text": "Rahul Sharma"
    },
    {
      "entity_type": "EMAIL_ADDRESS",
      "start": 44,
      "end": 62,
      "score": 1.0,
      "matched_text": "rahul@example.com"
    },
    {
      "entity_type": "PAN_CARD",
      "start": 71,
      "end": 81,
      "score": 0.85,
      "matched_text": "ABCDE1234F"
    }
  ],
  "stats": {
    "total_detections": 3,
    "entity_counts": {
      "PERSON": 1,
      "EMAIL_ADDRESS": 1,
      "PAN_CARD": 1
    },
    "processing_ms": 84
  }
}
```
Note: `matched_text` only appears when `SHOW_MATCHED_TEXT=true` in env config.

---

## POST `/redact`
Detect and redact PII in one pass.

**Request**: Same shape as `/analyze`.

**Success — 200**:
```json
{
  "redacted_text": "Hi, my name is [REDACTED_PERSON] and my email is [REDACTED_EMAIL_ADDRESS]. My PAN is [REDACTED_PAN_CARD].",
  "detections": [
    {
      "entity_type": "PERSON",
      "start": 15,
      "end": 27,
      "score": 0.85
    },
    {
      "entity_type": "EMAIL_ADDRESS",
      "start": 44,
      "end": 62,
      "score": 1.0
    },
    {
      "entity_type": "PAN_CARD",
      "start": 71,
      "end": 81,
      "score": 0.85
    }
  ],
  "stats": {
    "total_detections": 3,
    "entity_counts": {"PERSON": 1, "EMAIL_ADDRESS": 1, "PAN_CARD": 1},
    "processing_ms": 91
  }
}
```

---

## POST `/redact/batch`
Redact an array of texts. Max 50 items.

**Request**:
```json
{
  "items": [
    {"text": "Call John at 9876543210", "entities": null},
    {"text": "Token: eyJhbGci...signature", "entities": ["JWT_TOKEN"]}
  ]
}
```

**Success — 200**:
```json
{
  "results": [
    {
      "index": 0,
      "redacted_text": "Call [REDACTED_PERSON] at [REDACTED_PHONE_NUMBER]",
      "detections": [...],
      "stats": {...}
    },
    {
      "index": 1,
      "redacted_text": "Token: [REDACTED_JWT_TOKEN]",
      "detections": [...],
      "stats": {...}
    }
  ],
  "batch_stats": {
    "total_items": 2,
    "total_detections": 3,
    "processing_ms": 210
  }
}
```

**Error — 413**:
```json
{"error": "BATCH_TOO_LARGE", "detail": "Batch size 51 exceeds maximum of 50.", "timestamp": "..."}
```

---

## POST `/verify`
Check a redaction for missed detections. Useful for testing and audit.

**Request**:
```json
{
  "original_text": "My email is rahul@example.com and phone is 9876543210",
  "redacted_text": "My email is [REDACTED_EMAIL_ADDRESS] and phone is 9876543210"
}
```

**Success — 200**:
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
When all PII is redacted: `{"missed_detections": [], "is_clean": true, "missed_count": 0}`

---

## GET `/entities`
List all supported entity types grouped by category.

**Success — 200**:
```json
{
  "groups": {
    "standard_pii": [
      {"entity_type": "PERSON", "description": "Full name of a person", "method": "spacy_ner"},
      {"entity_type": "EMAIL_ADDRESS", "description": "Email address", "method": "regex"},
      {"entity_type": "PHONE_NUMBER", "description": "Phone number", "method": "regex"},
      {"entity_type": "CREDIT_CARD", "description": "Credit/debit card number", "method": "regex_luhn"},
      {"entity_type": "IP_ADDRESS", "description": "IPv4 or IPv6 address", "method": "regex"},
      {"entity_type": "US_SSN", "description": "US Social Security Number", "method": "regex"},
      {"entity_type": "LOCATION", "description": "Geographic location", "method": "spacy_ner"},
      {"entity_type": "DATE_TIME", "description": "Date or time expression", "method": "spacy_ner"},
      {"entity_type": "URL", "description": "Web URL", "method": "regex"},
      {"entity_type": "IBAN_CODE", "description": "International bank account number", "method": "regex_checksum"}
    ],
    "security": [
      {"entity_type": "JWT_TOKEN", "description": "JSON Web Token", "method": "custom_regex"},
      {"entity_type": "AWS_ACCESS_KEY", "description": "AWS IAM access key ID", "method": "custom_regex"},
      {"entity_type": "AWS_SECRET_KEY", "description": "AWS IAM secret access key", "method": "custom_regex_context"},
      {"entity_type": "DB_CONNECTION_STRING", "description": "Database connection URL with credentials", "method": "custom_regex"},
      {"entity_type": "INTERNAL_SERVER_PATH", "description": "Internal Unix server file path", "method": "custom_regex"}
    ],
    "financial_india": [
      {"entity_type": "PAN_CARD", "description": "Indian Permanent Account Number", "method": "custom_regex_context"},
      {"entity_type": "AADHAAR_NUMBER", "description": "Indian Aadhaar UID", "method": "custom_regex_context"},
      {"entity_type": "BANK_ACCOUNT_NUMBER", "description": "Indian bank account number", "method": "custom_regex_context"}
    ]
  },
  "total": 18
}
```

---

## GET `/health`
Liveness check.

**Success — 200**:
```json
{
  "status": "ok",
  "engine_ready": true,
  "spacy_model": "en_core_web_lg",
  "total_recognizers": 18,
  "custom_recognizers": 8,
  "uptime_seconds": 1420
}
```

**When engine failed to load — 503**:
```json
{
  "status": "degraded",
  "engine_ready": false,
  "error": "spaCy model en_core_web_lg not found. Run: python -m spacy download en_core_web_lg"
}
```

---

## OpenAPI
Auto-generated at:
- Swagger UI: `http://localhost:8001/docs`
- ReDoc: `http://localhost:8001/redoc`
