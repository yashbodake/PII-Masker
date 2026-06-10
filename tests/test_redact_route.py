from tests.fixtures.sample_texts import TEXTS

def test_redact_basic(client):
    """Verify standard PII is redacted with proper placeholders."""
    resp = client.post("/redact", json={"text": TEXTS["with_email"]})
    assert resp.status_code == 200
    data = resp.json()
    assert "redacted_text" in data
    assert "detections" in data
    assert "stats" in data
    
    assert data["redacted_text"] == "Please contact [REDACTED_EMAIL_ADDRESS] for help."
    assert data["stats"]["total_detections"] == 1
    assert data["stats"]["entity_counts"]["EMAIL_ADDRESS"] == 1
    assert "matched_text" not in data["detections"][0]

def test_redact_custom_entities(client):
    """Verify custom entities (JWT, AWS, DB, Path, PAN) are redacted correctly."""
    # Test JWT Redaction
    resp = client.post("/redact", json={"text": TEXTS["with_jwt"], "entities": ["JWT_TOKEN"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["redacted_text"] == "Token: [REDACTED_JWT_TOKEN]"
    
    # Test AWS Access Key Redaction
    resp = client.post("/redact", json={"text": TEXTS["with_aws_key"], "entities": ["AWS_ACCESS_KEY"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["redacted_text"] == "Access key: [REDACTED_AWS_ACCESS_KEY] found in config."
    
    # Test DB connection string
    resp = client.post("/redact", json={"text": TEXTS["with_db_url"], "entities": ["DB_CONNECTION_STRING"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["redacted_text"] == "DB URL: [REDACTED_DB_CONNECTION_STRING]"
    
    # Test path
    resp = client.post("/redact", json={"text": TEXTS["with_path"], "entities": ["INTERNAL_SERVER_PATH"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["redacted_text"] == "Error at [REDACTED_INTERNAL_SERVER_PATH] line 42"
    
    # Test PAN Card
    resp = client.post("/redact", json={"text": TEXTS["with_pan"], "entities": ["PAN_CARD"]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["redacted_text"] == "Customer PAN card: [REDACTED_PAN_CARD] issued in 2020."

def test_redact_with_filter(client):
    """Verify that specifying the entities filter only redacts requested types."""
    text = "Hello John Smith, my email is john.smith@example.com."
    resp = client.post("/redact", json={"text": text, "entities": ["EMAIL_ADDRESS"]})
    assert resp.status_code == 200
    data = resp.json()
    
    # Only email should be redacted, name "John Smith" should remain
    assert "john.smith@example.com" not in data["redacted_text"]
    assert "[REDACTED_EMAIL_ADDRESS]" in data["redacted_text"]
    assert "John Smith" in data["redacted_text"]
    assert "[REDACTED_PERSON]" not in data["redacted_text"]

def test_redact_empty_text(client):
    """Verify that empty text triggers 422 with EMPTY_TEXT."""
    resp = client.post("/redact", json={"text": "   "})
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "EMPTY_TEXT"

def test_redact_too_long(client):
    """Verify that text exceeding the max length triggers 413 with TEXT_TOO_LONG."""
    long_text = "a" * 50001
    resp = client.post("/redact", json={"text": long_text})
    assert resp.status_code == 413
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "TEXT_TOO_LONG"

def test_redact_invalid_entity(client):
    """Verify that invalid entity filters trigger 422 with INVALID_ENTITY."""
    resp = client.post("/redact", json={"text": "some text", "entities": ["NOT_A_REAL_ENTITY"]})
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "INVALID_ENTITY"

def test_redact_show_matched_text(client, monkeypatch):
    """Verify that matched_text is returned in detections when SHOW_MATCHED_TEXT is enabled."""
    from app.config import settings
    monkeypatch.setattr(settings, "SHOW_MATCHED_TEXT", True)
    
    resp = client.post("/redact", json={"text": TEXTS["with_email"]})
    assert resp.status_code == 200
    data = resp.json()
    
    assert data["detections"][0]["matched_text"] == "support@example.com"
