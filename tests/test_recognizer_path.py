import pytest
from app.recognizers.recognizer_path import InternalPathRecognizer
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from app.engine.analyzer import get_engine


@pytest.fixture(scope="module")
def path_engine():
    """Create AnalyzerEngine loaded with InternalPathRecognizer.

    Reuses the NLP engine already initialised by conftest.py so that spaCy
    en_core_web_lg is not loaded a second time (which would cause a ~60 s delay).
    """
    session_engine = get_engine()
    registry = RecognizerRegistry()
    registry.add_recognizer(InternalPathRecognizer())
    return AnalyzerEngine(
        nlp_engine=session_engine.nlp_engine,
        registry=registry,
    )


def test_internal_paths_detected(path_engine):
    """Verify that absolute Unix paths are detected with subgroup offsets."""
    paths = [
        "/etc/passwd",
        "/var/log/nginx/access.log",
        "/home/ubuntu/.ssh/id_rsa",
    ]
    for path in paths:
        text = f"Check file: '{path}' for info"
        results = path_engine.analyze(
            text=text, language="en", entities=["INTERNAL_SERVER_PATH"]
        )
        assert len(results) == 1, f"Expected 1 result for path {path!r}, got {len(results)}"
        assert results[0].entity_type == "INTERNAL_SERVER_PATH"
        assert results[0].score >= 0.6  # may be boosted above 0.6 by context words
        # Verify that we extracted ONLY the path — not the surrounding quote
        assert text[results[0].start : results[0].end] == path


def test_web_and_api_paths_ignored(path_engine):
    """Verify that standard API and static web asset paths are ignored."""
    texts = [
        "The api endpoint is /api/v1/users",
        "Load asset from /static/css/main.css",
        "Goto website /etcetera/new",
    ]
    for text in texts:
        results = path_engine.analyze(
            text=text, language="en", entities=["INTERNAL_SERVER_PATH"]
        )
        assert len(results) == 0, f"Expected 0 results for {text!r}, got {len(results)}"
