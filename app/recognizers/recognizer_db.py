from presidio_analyzer import PatternRecognizer, Pattern

class DbConnectionStringRecognizer(PatternRecognizer):
    """Detects database connection strings with credentials."""

    PATTERNS = [
        Pattern(
            name="db_connection_string",
            regex=r'(?i)(postgresql|postgres|mysql|mongodb|redis|mssql|sqlite)\+?[a-z]*://[^\s"\']+',
            score=0.85,
        )
    ]
    CONTEXT = ["db", "database", "conn", "connection", "url", "uri", "host", "port", "user", "password"]

    def __init__(self):
        super().__init__(
            supported_entity="DB_CONNECTION_STRING",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
