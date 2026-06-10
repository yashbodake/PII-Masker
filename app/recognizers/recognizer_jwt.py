from presidio_analyzer import PatternRecognizer, Pattern

class JwtTokenRecognizer(PatternRecognizer):
    """Detects JWT tokens by their three-part base64url structure."""

    PATTERNS = [
        Pattern(
            name="jwt_token",
            regex=r'\beyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\b',
            score=0.9,
        )
    ]
    CONTEXT = ["token", "jwt", "bearer", "authorization", "auth"]

    def __init__(self):
        super().__init__(
            supported_entity="JWT_TOKEN",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
