import pytest
from app.recognizers.recognizer_india import (
    PanCardRecognizer,
    AadhaarRecognizer,
    BankAccountRecognizer,
)
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from app.engine.analyzer import get_engine


@pytest.fixture(scope="module")
def india_engine():
    """Create AnalyzerEngine loaded with India financial recognizers."""
    session_engine = get_engine()
    registry = RecognizerRegistry()
    registry.add_recognizer(PanCardRecognizer())
    registry.add_recognizer(AadhaarRecognizer())
    registry.add_recognizer(BankAccountRecognizer())
    return AnalyzerEngine(nlp_engine=session_engine.nlp_engine, registry=registry)


def test_pan_card_detected(india_engine):
    """Verify PAN card is detected with correct offsets."""
    text = "Permanent Account Number: ABCDE1234F."
    results = india_engine.analyze(text=text, language="en", entities=["PAN_CARD"])
    assert len(results) == 1
    assert results[0].entity_type == "PAN_CARD"
    assert results[0].score >= 0.75
    assert text[results[0].start : results[0].end] == "ABCDE1234F"


def test_pan_card_invalid_format(india_engine):
    """Verify that wrong format PAN does not trigger detection."""
    text = "PAN card is ABCDE12345."
    results = india_engine.analyze(text=text, language="en", entities=["PAN_CARD"])
    assert len(results) == 0


def test_aadhaar_with_context(india_engine):
    """Verify Aadhaar card is detected when context is present."""
    text = "My Aadhaar Card is 2345 6789 0123"
    results = india_engine.analyze(
        text=text, language="en", entities=["AADHAAR_NUMBER"], score_threshold=0.4
    )
    assert len(results) == 1
    assert results[0].entity_type == "AADHAAR_NUMBER"
    assert results[0].score > 0.4  # Boosted by context
    assert text[results[0].start : results[0].end] == "2345 6789 0123"


def test_aadhaar_invalid_start(india_engine):
    """Verify Aadhaar starting with 0 is ignored."""
    text = "Aadhaar number: 0123 4567 8901"
    results = india_engine.analyze(
        text=text, language="en", entities=["AADHAAR_NUMBER"]
    )
    assert len(results) == 0


def test_bank_account_with_context(india_engine):
    """Verify bank account is detected when context words are near."""
    text = "Please credit account number 123456789012"
    results = india_engine.analyze(
        text=text,
        language="en",
        entities=["BANK_ACCOUNT_NUMBER"],
        score_threshold=0.4,
    )
    assert len(results) == 1
    assert results[0].entity_type == "BANK_ACCOUNT_NUMBER"
    assert results[0].score >= 0.4  # Boosted above threshold by "account"
    assert text[results[0].start : results[0].end] == "123456789012"


def test_bank_account_no_context_filtered(india_engine):
    """Verify bank account without context is filtered at default threshold (0.4).

    The text deliberately contains only generic words ('number' is NOT in the
    context list for BankAccountRecognizer), so the base score of 0.3 is not
    boosted above 0.4 and the result is filtered out.
    """
    text = "Here is a number 123456789012"
    results = india_engine.analyze(
        text=text,
        language="en",
        entities=["BANK_ACCOUNT_NUMBER"],
        score_threshold=0.4,
    )
    assert len(results) == 0
