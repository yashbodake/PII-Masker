import re
from typing import List
from presidio_analyzer import PatternRecognizer, Pattern, RecognizerResult

class AwsKeyRecognizer(PatternRecognizer):
    """Detects AWS Access Key IDs."""

    PATTERNS = [
        Pattern(
            name="aws_access_key",
            regex=r'\b(AKIA|ABIA|ACCA|ASIA)[A-Z0-9]{16}\b',
            score=0.85,
        )
    ]
    CONTEXT = ["aws", "amazon", "access", "key"]

    def __init__(self):
        super().__init__(
            supported_entity="AWS_ACCESS_KEY",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )

class AwsSecretKeyRecognizer(PatternRecognizer):
    """Detects AWS Secret Access Keys and extracts only the key subgroup."""

    PATTERNS = [
        Pattern(
            name="aws_secret_key",
            regex=r'(?i)(?:aws.?secret|secret.?key|aws.?secret.?access.?key)\s*[=:"\s]+([A-Za-z0-9/+=]{40})',
            score=0.75,
        )
    ]
    CONTEXT = ["aws", "secret", "key", "access"]

    def __init__(self):
        super().__init__(
            supported_entity="AWS_SECRET_KEY",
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
