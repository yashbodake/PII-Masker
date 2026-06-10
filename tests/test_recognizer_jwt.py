import pytest
from app.recognizers.recognizer_jwt import JwtTokenRecognizer
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from app.engine.analyzer import get_engine


@pytest.fixture(scope="module")
def jwt_engine():
    """Create AnalyzerEngine loaded with JwtTokenRecognizer."""
    session_engine = get_engine()
    registry = RecognizerRegistry()
    registry.add_recognizer(JwtTokenRecognizer())
    return AnalyzerEngine(nlp_engine=session_engine.nlp_engine, registry=registry)


def test_jwt_detected(jwt_engine):
    """Verify that valid JWT token is detected."""
    text = (
        "Authorization: Bearer "
        "eyJhbGciOiJIUzI1NiJ9"
        ".eyJ1c2VyIjoiYWRtaW4ifQ"
        ".SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
    )
    results = jwt_engine.analyze(text=text, language="en", entities=["JWT_TOKEN"])
    assert len(results) == 1
    assert results[0].entity_type == "JWT_TOKEN"
    assert results[0].score >= 0.85


def test_plain_base64_not_detected(jwt_engine):
    """Verify that plain base64 string is not detected as JWT."""
    text = "here is some base64 data: dGhpcyBpcyBub3QgYSBqd3Q="
    results = jwt_engine.analyze(text=text, language="en", entities=["JWT_TOKEN"])
    assert len(results) == 0
