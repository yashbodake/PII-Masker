import pytest
from app.recognizers.recognizer_aws import AwsKeyRecognizer, AwsSecretKeyRecognizer
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from app.engine.analyzer import get_engine


@pytest.fixture(scope="module")
def aws_engine():
    """Create AnalyzerEngine loaded with AWS recognizers."""
    session_engine = get_engine()
    registry = RecognizerRegistry()
    registry.add_recognizer(AwsKeyRecognizer())
    registry.add_recognizer(AwsSecretKeyRecognizer())
    return AnalyzerEngine(nlp_engine=session_engine.nlp_engine, registry=registry)


def test_aws_access_key_detected(aws_engine):
    """Verify that AWS Access Key IDs are detected with correct offsets."""
    text = "My AWS key is AKIAIOSFODNN7EXAMPLE."
    results = aws_engine.analyze(text=text, language="en", entities=["AWS_ACCESS_KEY"])
    assert len(results) == 1
    assert results[0].entity_type == "AWS_ACCESS_KEY"
    assert results[0].score >= 0.85
    assert text[results[0].start : results[0].end] == "AKIAIOSFODNN7EXAMPLE"


def test_aws_access_key_wrong_prefix(aws_engine):
    """Verify that wrong prefix does not trigger AWS Access Key detection."""
    text = "My key is BKIAIOSFODNN7EXAMPLE."
    results = aws_engine.analyze(text=text, language="en", entities=["AWS_ACCESS_KEY"])
    assert len(results) == 0


def test_aws_secret_key_detected(aws_engine):
    """Verify that AWS Secret Keys are matched and only the secret value is extracted."""
    text = 'aws_secret_access_key = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"'
    results = aws_engine.analyze(text=text, language="en", entities=["AWS_SECRET_KEY"])
    assert len(results) == 1
    assert results[0].entity_type == "AWS_SECRET_KEY"
    assert results[0].score >= 0.75
    # Verify subgroup offsets: only the key itself, not the prefix assignment string
    assert text[results[0].start : results[0].end] == "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
