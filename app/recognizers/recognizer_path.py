import re
from typing import List
from presidio_analyzer import PatternRecognizer, Pattern, RecognizerResult

class InternalPathRecognizer(PatternRecognizer):
    """Detects internal Unix absolute file paths."""

    PATTERNS = [
        Pattern(
            name="internal_server_path",
            regex=r'(?:^|[\s"\'`])(/(?:etc|var|home|usr|root|opt|srv|proc|sys|tmp)/[^\s"\'`\)]*)',
            score=0.6,
        )
    ]
    CONTEXT = ["path", "file", "dir", "directory", "folder", "root"]

    def __init__(self):
        super().__init__(
            supported_entity="INTERNAL_SERVER_PATH",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
        self.compiled_regex = re.compile(self.PATTERNS[0].regex)

    def analyze(self, text: str, entities: List[str], nlp_artifacts=None, regex_flags=None) -> List[RecognizerResult]:
        results = super().analyze(text, entities, nlp_artifacts, regex_flags)
        for result in results:
            matched_text = text[result.start:result.end]
            match = self.compiled_regex.search(matched_text)
            if match:
                try:
                    rel_start = match.start(1)
                    rel_end = match.end(1)
                    result.start = result.start + rel_start
                    result.end = result.start + (rel_end - rel_start)
                except IndexError:
                    pass
        return results
