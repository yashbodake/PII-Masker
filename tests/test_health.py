def test_health_check(client):
    """Verify that the /health endpoint returns successfully with engine details."""
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["engine_ready"] is True
    assert data["spacy_model"] == "en_core_web_lg"
    assert data["custom_recognizers"] == 8
    assert data["total_recognizers"] > 0
    assert "uptime_seconds" in data

def test_entities_endpoint(client):
    """Verify that the /entities endpoint returns all 18 configured entity types."""
    resp = client.get("/entities")
    assert resp.status_code == 200
    data = resp.json()
    assert "groups" in data
    assert data["total"] == 18
    
    groups = data["groups"]
    assert len(groups["standard_pii"]) == 10
    assert len(groups["security"]) == 5
    assert len(groups["financial_india"]) == 3
    
    # Check some entity type names
    standard_types = [item["entity_type"] for item in groups["standard_pii"]]
    assert "PERSON" in standard_types
    assert "EMAIL_ADDRESS" in standard_types
    
    security_types = [item["entity_type"] for item in groups["security"]]
    assert "JWT_TOKEN" in security_types
    
    financial_types = [item["entity_type"] for item in groups["financial_india"]]
    assert "PAN_CARD" in financial_types
