def test_batch_redact_basic(client):
    """Verify batch redaction works and preserves ordering."""
    items = [
        {"text": "Call John Smith at 9876543210", "entities": None},
        {"text": "Send JWT to server: eyJhbGciOiJIUzI1NiJ9.eyJ1IjoicmFodWwifQ.sig", "entities": ["JWT_TOKEN"]}
    ]
    
    resp = client.post("/redact/batch", json={"items": items})
    assert resp.status_code == 200
    data = resp.json()
    
    assert "results" in data
    assert "batch_stats" in data
    
    results = data["results"]
    assert len(results) == 2
    
    # Verify index and order preservation
    assert results[0]["index"] == 0
    assert "[REDACTED_PERSON]" in results[0]["redacted_text"]
    assert "[REDACTED_PHONE_NUMBER]" in results[0]["redacted_text"]
    
    assert results[1]["index"] == 1
    assert "eyJhbGci" not in results[1]["redacted_text"]
    assert "[REDACTED_JWT_TOKEN]" in results[1]["redacted_text"]
    
    # Verify stats
    assert data["batch_stats"]["total_items"] == 2
    assert data["batch_stats"]["total_detections"] == 3

def test_batch_redact_too_large(client):
    """Verify that a batch with 51 items triggers 413 BATCH_TOO_LARGE."""
    # Create 51 items
    items = [{"text": "Hello world"}] * 51
    resp = client.post("/redact/batch", json={"items": items})
    assert resp.status_code == 413
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "BATCH_TOO_LARGE"

def test_batch_redact_empty_item(client):
    """Verify that an empty item in the batch triggers 422 with EMPTY_TEXT."""
    items = [
        {"text": "Valid text"},
        {"text": "   "}
    ]
    resp = client.post("/redact/batch", json={"items": items})
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "EMPTY_TEXT"

def test_batch_redact_invalid_entity(client):
    """Verify that an invalid entity filter in the batch triggers 422 INVALID_ENTITY."""
    items = [
        {"text": "Valid text", "entities": ["NOT_REAL"]}
    ]
    resp = client.post("/redact/batch", json={"items": items})
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "INVALID_ENTITY"
