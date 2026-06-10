from tests.fixtures.sample_texts import TEXTS

def test_analyze_email(client):
    """Verify that the /analyze endpoint detects emails and obeys settings."""
    resp = client.post("/analyze", json={"text": TEXTS["with_email"]})
    assert resp.status_code == 200
    data = resp.json()
    assert "detections" in data
    assert "stats" in data
    
    # Check that email is detected
    email_detections = [d for d in data["detections"] if d["entity_type"] == "EMAIL_ADDRESS"]
    assert len(email_detections) == 1
    assert email_detections[0]["start"] == 15
    assert email_detections[0]["end"] == 34
    assert email_detections[0]["score"] > 0.4
    
    # By default, SHOW_MATCHED_TEXT is False
    assert "matched_text" not in email_detections[0]

def test_analyze_person(client):
    """Verify that the /analyze endpoint detects persons."""
    resp = client.post("/analyze", json={"text": TEXTS["with_person"]})
    assert resp.status_code == 200
    data = resp.json()
    
    person_detections = [d for d in data["detections"] if d["entity_type"] == "PERSON"]
    assert len(person_detections) >= 1
    assert person_detections[0]["score"] > 0.4

def test_analyze_with_filter(client):
    """Verify that specifying the entities filter only detects requested types."""
    text = "Hello John, email me at john@example.com."
    resp = client.post("/analyze", json={"text": text, "entities": ["EMAIL_ADDRESS"]})
    assert resp.status_code == 200
    data = resp.json()
    
    entity_types = {d["entity_type"] for d in data["detections"]}
    assert "EMAIL_ADDRESS" in entity_types
    assert "PERSON" not in entity_types

def test_analyze_empty_text(client):
    """Verify that empty text triggers 422 with EMPTY_TEXT."""
    resp = client.post("/analyze", json={"text": "   "})
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "EMPTY_TEXT"

def test_analyze_too_long(client):
    """Verify that text exceeding the max length triggers 413 with TEXT_TOO_LONG."""
    long_text = "a" * 50001
    resp = client.post("/analyze", json={"text": long_text})
    assert resp.status_code == 413
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "TEXT_TOO_LONG"

def test_analyze_invalid_entity(client):
    """Verify that invalid entity filters trigger 422 with INVALID_ENTITY."""
    resp = client.post("/analyze", json={"text": "some text", "entities": ["NOT_A_REAL_ENTITY"]})
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert data["detail"]["error"] == "INVALID_ENTITY"

def test_analyze_show_matched_text(client, monkeypatch):
    """Verify that matched_text is returned when SHOW_MATCHED_TEXT is enabled."""
    from app.config import settings
    monkeypatch.setattr(settings, "SHOW_MATCHED_TEXT", True)
    resp = client.post("/analyze", json={"text": TEXTS["with_email"]})
    assert resp.status_code == 200
    data = resp.json()
    email_detections = [d for d in data["detections"] if d["entity_type"] == "EMAIL_ADDRESS"]
    assert len(email_detections) == 1
    assert email_detections[0]["matched_text"] == "support@example.com"
