# Testing Conventions — PIIMasker

## Structure
```
tests/
├── conftest.py                   ← TestClient + engine init fixture
├── fixtures/
│   └── sample_texts.py           ← sample text constants (no real PII)
├── test_analyze_route.py         ← /analyze endpoint integration tests
├── test_redact_route.py          ← /redact endpoint integration tests
├── test_batch_redact.py          ← /redact/batch tests
├── test_verify_route.py          ← /verify tests
├── test_health.py                ← /health tests
├── test_recognizer_jwt.py        ← unit tests for JwtTokenRecognizer
├── test_recognizer_aws.py        ← unit tests for AWS recognizers
├── test_recognizer_db.py         ← unit tests for DbConnectionStringRecognizer
├── test_recognizer_path.py       ← unit tests for InternalPathRecognizer
└── test_recognizer_india.py      ← unit tests for PAN/Aadhaar/BankAccount
```

## conftest.py Pattern
```python
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.engine.analyzer import init_engine

@pytest.fixture(scope="session", autouse=True)
def initialise_engine():
    """Init the Presidio engine once for the entire test session."""
    init_engine()

@pytest.fixture
def client():
    return TestClient(app)
```
`scope="session"` is critical — engine init with spaCy takes ~2 seconds. Don't repeat it per test.

## Recognizer Unit Tests
Test recognizers directly — no HTTP overhead:
```python
from app.recognizers.recognizer_jwt import JwtTokenRecognizer
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry

@pytest.fixture(scope="module")
def jwt_engine():
    registry = RecognizerRegistry()
    registry.add_recognizer(JwtTokenRecognizer())
    return AnalyzerEngine(registry=registry)

def test_jwt_detected(jwt_engine):
    text = "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJ1c2VyIjoiYWRtaW4ifQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    results = jwt_engine.analyze(text=text, language="en", entities=["JWT_TOKEN"])
    assert len(results) == 1
    assert results[0].entity_type == "JWT_TOKEN"
    assert results[0].score >= 0.85

def test_plain_base64_not_detected(jwt_engine):
    text = "here is some base64 data: dGhpcyBpcyBub3QgYSBqd3Q="
    results = jwt_engine.analyze(text=text, language="en", entities=["JWT_TOKEN"])
    assert len(results) == 0
```

## Route Integration Tests
```python
def test_redact_email(client):
    resp = client.post("/redact", json={"text": "email me at test@example.com"})
    assert resp.status_code == 200
    data = resp.json()
    assert "test@example.com" not in data["redacted_text"]
    assert "[REDACTED_EMAIL_ADDRESS]" in data["redacted_text"]

def test_placeholder_format(client):
    resp = client.post("/redact", json={"text": "my pan is ABCDE1234F"})
    assert "[REDACTED_PAN_CARD]" in resp.json()["redacted_text"]

def test_non_pii_preserved(client):
    resp = client.post("/redact", json={"text": "Hello world, email: test@x.com"})
    assert "Hello world, email:" in resp.json()["redacted_text"]
```

## Sample Text Fixtures
Keep in `tests/fixtures/sample_texts.py` — never real PII:
```python
TEXTS = {
    "with_email": "Please contact support@example.com for help.",
    "with_pan": "Customer PAN card: ABCDE1234F issued in 2020.",
    "with_jwt": "Token: eyJhbGciOiJIUzI1NiJ9.eyJ1IjoiYWRtaW4ifQ.fake_sig_here",
    "with_aws_key": "Access key: AKIAIOSFODNN7EXAMPLE found in config.",
    "with_db_url": "DB URL: postgresql://admin:pass123@localhost:5432/mydb",
    "with_path": "Error at /etc/nginx/nginx.conf line 42",
    "clean": "The weather today is sunny and warm.",
}
```

## Coverage Target
```bash
pytest --cov=app tests/ --cov-report=term-missing
```
Target: >75% for `app/recognizers/` and `app/redactor/`
