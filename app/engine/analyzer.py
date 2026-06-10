import logging
from typing import Optional
from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
from app.recognizers.registry import get_all_custom_recognizers

logger = logging.getLogger(__name__)

_engine: Optional[AnalyzerEngine] = None
_init_error: Optional[str] = None

def get_engine() -> AnalyzerEngine:
    """Return the singleton AnalyzerEngine. Raises RuntimeError if not initialised."""
    global _engine
    if _engine is None:
        if _init_error:
            raise RuntimeError(f"Analyzer engine failed to initialise: {_init_error}")
        raise RuntimeError("Analyzer engine not initialised. Call init_engine() first.")
    return _engine

def get_init_error() -> Optional[str]:
    """Return the error message if engine initialization failed, or None."""
    global _init_error
    return _init_error

def init_engine() -> None:
    """Initialise Presidio AnalyzerEngine with all built-in and custom recognizers.
    Called once at FastAPI startup. Never call from request handlers.
    """
    global _engine, _init_error
    logger.info("Initialising Presidio AnalyzerEngine...")
    try:
        registry = RecognizerRegistry()
        registry.load_predefined_recognizers()
        
        # Register custom recognizers
        for recognizer in get_all_custom_recognizers():
            registry.add_recognizer(recognizer)
            logger.info(f"Registered custom recognizer: {recognizer.__class__.__name__}")
            
        # Configure NLP engine to use en_core_web_lg
        from presidio_analyzer.nlp_engine import NlpEngineProvider
        
        nlp_configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_lg"}],
        }
        provider = NlpEngineProvider(nlp_configuration=nlp_configuration)
        nlp_engine = provider.create_engine()
        
        _engine = AnalyzerEngine(nlp_engine=nlp_engine, registry=registry)
        _init_error = None
        logger.info("Presidio AnalyzerEngine initialised successfully with en_core_web_lg.")
    except Exception as e:
        _engine = None
        _init_error = str(e)
        logger.error(f"Failed to initialise Presidio AnalyzerEngine: {e}", exc_info=True)
