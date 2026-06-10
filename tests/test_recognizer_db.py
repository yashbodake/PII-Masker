import pytest
from app.recognizers.recognizer_db import DbConnectionStringRecognizer
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from app.engine.analyzer import get_engine


@pytest.fixture(scope="module")
def db_engine():
    """Create AnalyzerEngine loaded with DbConnectionStringRecognizer."""
    session_engine = get_engine()
    registry = RecognizerRegistry()
    registry.add_recognizer(DbConnectionStringRecognizer())
    return AnalyzerEngine(nlp_engine=session_engine.nlp_engine, registry=registry)


def test_db_connection_strings_detected(db_engine):
    """Verify that various database connection URLs are detected correctly."""
    urls = [
        "postgresql://admin:password123@localhost:5432/mydb",
        "mongodb://user:pass@cluster.mongodb.net/prod",
        "mysql://root:secret@192.168.1.10:3306/customers",
        "redis://:foobar@127.0.0.1:6379/0",
    ]
    for url in urls:
        text = f"The database is at {url}"
        results = db_engine.analyze(
            text=text, language="en", entities=["DB_CONNECTION_STRING"]
        )
        assert len(results) == 1
        assert results[0].entity_type == "DB_CONNECTION_STRING"
        assert results[0].score >= 0.85
        assert text[results[0].start : results[0].end] == url


def test_db_mention_not_detected(db_engine):
    """Verify that raw database mentions without URLs are not detected."""
    text = "We use postgresql for prod and mysql for staging."
    results = db_engine.analyze(
        text=text, language="en", entities=["DB_CONNECTION_STRING"]
    )
    assert len(results) == 0
