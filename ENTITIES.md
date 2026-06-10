# Entity Catalogue — PIIMasker

> **AGENT INSTRUCTION**: This is the single source of truth for all entity types.
> Entity type strings (UPPER_SNAKE_CASE) must be used exactly as written here
> across all recognizers, API responses, and tests. Never invent a new entity
> type without adding it to this file first.

---

## Group 1 — Standard PII (Presidio built-in)
These come from Presidio's default recognizers. No custom code needed.

| Entity Type | Placeholder | Detection Method | Example |
|---|---|---|---|
| `PERSON` | `[REDACTED_PERSON]` | spaCy NER | "John Smith" |
| `EMAIL_ADDRESS` | `[REDACTED_EMAIL_ADDRESS]` | Regex | "john@example.com" |
| `PHONE_NUMBER` | `[REDACTED_PHONE_NUMBER]` | Regex + context | "+91-9876543210" |
| `CREDIT_CARD` | `[REDACTED_CREDIT_CARD]` | Regex + Luhn check | "4111 1111 1111 1111" |
| `IP_ADDRESS` | `[REDACTED_IP_ADDRESS]` | Regex | "192.168.1.100" |
| `US_SSN` | `[REDACTED_US_SSN]` | Regex | "123-45-6789" |
| `LOCATION` | `[REDACTED_LOCATION]` | spaCy NER | "Mumbai" |
| `DATE_TIME` | `[REDACTED_DATE_TIME]` | spaCy NER | "10th January 2024" |
| `URL` | `[REDACTED_URL]` | Regex | "https://internal.corp.com" |
| `IBAN_CODE` | `[REDACTED_IBAN_CODE]` | Regex + checksum | "GB29 NWBK 6016 1331 9268 19" |

---

## Group 2 — Security / IT Entities (Custom recognizers — Day 2)
These are entities specific to IT systems and security contexts.
Each is implemented as a custom `PatternRecognizer` in `app/recognizers/`.

### JWT_TOKEN
**File**: `app/recognizers/recognizer_jwt.py`
**Class**: `JwtTokenRecognizer`
**Placeholder**: `[REDACTED_JWT_TOKEN]`
**Pattern logic**:
```
Three base64url segments separated by dots.
Segment 1 (header): base64url, typically 20-50 chars
Segment 2 (payload): base64url, typically 50-500 chars
Segment 3 (signature): base64url, typically 40-60 chars
```
**Regex**:
```python
r'\beyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b'
```
Rationale: JWT headers always start with `eyJ` (base64 of `{"`) — this is a reliable anchor.

**Positive examples**:
- `eyJhbGciOiJIUzI1NiJ9.eyJ1c2VyIjoiYWRtaW4ifQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c`

**Negative examples** (must NOT match):
- A plain base64 string without two dots
- URL query params that happen to look similar

---

### AWS_ACCESS_KEY
**File**: `app/recognizers/recognizer_aws.py`
**Class**: `AwsKeyRecognizer`
**Placeholder**: `[REDACTED_AWS_ACCESS_KEY]`
**Pattern**:
```python
r'\b(AKIA|ABIA|ACCA|ASIA)[A-Z0-9]{16}\b'
```
Rationale: AWS access key IDs always start with one of these 4-char prefixes.
Confidence: 0.85 (high — very specific pattern)

**Positive example**: `AKIAIOSFODNN7EXAMPLE`
**Negative example**: `BKIAIOSFODNN7EXAMPLE` (wrong prefix)

---

### AWS_SECRET_KEY
**File**: `app/recognizers/recognizer_aws.py` (same file as above)
**Class**: `AwsSecretKeyRecognizer`
**Placeholder**: `[REDACTED_AWS_SECRET_KEY]`
**Pattern**: 40-char alphanumeric+special with context words
```python
r'(?i)(?:aws.?secret|secret.?key|aws.?secret.?access.?key)\s*[=:"\s]+([A-Za-z0-9/+=]{40})'
```
Confidence: 0.75 (medium — needs context to be reliable)

---

### DB_CONNECTION_STRING
**File**: `app/recognizers/recognizer_db.py`
**Class**: `DbConnectionStringRecognizer`
**Placeholder**: `[REDACTED_DB_CONNECTION_STRING]`
**Pattern logic**: Match common DB URL schemes with credentials embedded
```python
r'(?i)(postgresql|postgres|mysql|mongodb|redis|mssql|sqlite)\+?[a-z]*://[^\s"\']+'
```
**Positive examples**:
- `postgresql://admin:password123@localhost:5432/mydb`
- `mongodb://user:pass@cluster.mongodb.net/prod`
- `mysql://root:secret@192.168.1.10:3306/customers`

---

### INTERNAL_SERVER_PATH
**File**: `app/recognizers/recognizer_path.py`
**Class**: `InternalPathRecognizer`
**Placeholder**: `[REDACTED_INTERNAL_SERVER_PATH]`
**Pattern logic**: Unix-style absolute paths that start with sensitive root dirs
```python
r'(?:^|[\s"\'`])(/(?:etc|var|home|usr|root|opt|srv|proc|sys|tmp)/[^\s"\'`\)]*)'
```
**Positive examples**:
- `/etc/passwd`, `/var/log/nginx/access.log`, `/home/ubuntu/.ssh/id_rsa`

**Negative examples** (must NOT match):
- `/api/v1/users` — API paths should not be redacted
- `/static/images/logo.png` — web asset paths

---

## Group 3 — Financial / India-Specific (Custom recognizers — Day 2)
These are relevant to Yash's NBFC/fintech production context (Sethu360, Yaani).

### PAN_CARD
**File**: `app/recognizers/recognizer_india.py`
**Class**: `PanCardRecognizer`
**Placeholder**: `[REDACTED_PAN_CARD]`
**Pattern**: Indian Permanent Account Number format
```python
r'\b[A-Z]{5}[0-9]{4}[A-Z]\b'
```
Context words to boost confidence: `["PAN", "pan", "permanent account", "income tax"]`
**Positive example**: `ABCDE1234F`
**Negative example**: `ABCDE12345` (ends with digit, not letter)

---

### AADHAAR_NUMBER
**File**: `app/recognizers/recognizer_india.py`
**Class**: `AadhaarRecognizer`
**Placeholder**: `[REDACTED_AADHAAR_NUMBER]`
**Pattern**: 12-digit number, optionally space/hyphen separated in groups of 4
```python
r'\b[2-9]{1}[0-9]{3}\s?[0-9]{4}\s?[0-9]{4}\b'
```
Context words: `["aadhaar", "aadhar", "uid", "unique identification"]`
Confidence without context: 0.4 | With context: 0.85
Note: First digit must be 2-9 (Aadhaar numbers don't start with 0 or 1)

**Positive example**: `2345 6789 0123`
**Negative example**: `0123 4567 8901` (starts with 0)

---

### BANK_ACCOUNT_NUMBER
**File**: `app/recognizers/recognizer_india.py`
**Class**: `BankAccountRecognizer`
**Placeholder**: `[REDACTED_BANK_ACCOUNT_NUMBER]`
**Pattern**: Indian bank account numbers (9–18 digits)
```python
r'\b[0-9]{9,18}\b'
```
Context words (REQUIRED — low-specificity pattern needs strong context):
`["account number", "acc no", "account no", "bank account", "saving account", "current account"]`
Confidence without context: 0.3 | With context: 0.75

---

## Confidence Score Reference
| Score | Meaning | Example |
|---|---|---|
| 0.85+ | Very high — pattern is highly specific | AWS access key prefix |
| 0.75 | High — pattern is specific with context | PAN card with context |
| 0.60 | Medium — pattern matches but needs review | Phone number |
| 0.40 | Low threshold — flag for manual review | Bank account (no context) |

Default minimum threshold: `0.4` (configurable via `MIN_SCORE` env var)

---

## Redaction Placeholder Format
```
[REDACTED_{ENTITY_TYPE}]
```
Examples:
- `[REDACTED_EMAIL_ADDRESS]`
- `[REDACTED_JWT_TOKEN]`
- `[REDACTED_PAN_CARD]`
- `[REDACTED_DB_CONNECTION_STRING]`

This format is intentionally verbose — it tells the downstream reader exactly
what was removed, which is more useful than a generic `[REDACTED]`.
