def test_verify_clean(client):
    """Verify that a properly redacted text returns is_clean: true."""
    original_text = "My name is John Smith and email is john@example.com."
    redacted_text = "My name is [REDACTED_PERSON] and email is [REDACTED_EMAIL_ADDRESS]."
    
    resp = client.post("/verify", json={
        "original_text": original_text,
        "redacted_text": redacted_text
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_clean"] is True
    assert data["missed_count"] == 0
    assert len(data["missed_detections"]) == 0

def test_verify_missed_pii(client):
    """Verify that missed PII is correctly flagged in verify response."""
    original_text = "My name is John Smith and email is john@example.com."
    # Only redacted person, missed email
    redacted_text = "My name is [REDACTED_PERSON] and email is john@example.com."
    
    resp = client.post("/verify", json={
        "original_text": original_text,
        "redacted_text": redacted_text
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_clean"] is False
    assert data["missed_count"] == 1
    
    missed = data["missed_detections"]
    assert len(missed) == 1
    assert missed[0]["entity_type"] == "EMAIL_ADDRESS"
    assert missed[0]["matched_text"] == "john@example.com"
    # Offsets should match the original text
    assert missed[0]["start"] == 35
    assert missed[0]["end"] == 51

def test_verify_partial_miss(client):
    """Verify that a partially redacted entity is flagged as missed."""
    original_text = "My email is john.smith@example.com"
    # Only redacted domain, left the username part
    redacted_text = "My email is john.smith@[REDACTED_EMAIL_ADDRESS]"
    
    resp = client.post("/verify", json={
        "original_text": original_text,
        "redacted_text": redacted_text
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_clean"] is False
    assert data["missed_count"] == 1
    assert data["missed_detections"][0]["entity_type"] == "EMAIL_ADDRESS"

def test_verify_empty_original(client):
    """Verify that empty original text triggers 422 with EMPTY_TEXT."""
    resp = client.post("/verify", json={
        "original_text": "   ",
        "redacted_text": "[REDACTED]"
    })
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "EMPTY_TEXT"

def test_verify_too_long(client):
    """Verify that text exceeding the max length triggers 413 with TEXT_TOO_LONG."""
    long_text = "a" * 50001
    resp = client.post("/verify", json={
        "original_text": long_text,
        "redacted_text": "abc"
    })
    assert resp.status_code == 413
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "TEXT_TOO_LONG"
