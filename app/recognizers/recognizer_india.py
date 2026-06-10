from presidio_analyzer import PatternRecognizer, Pattern

class PanCardRecognizer(PatternRecognizer):
    """Detects Indian PAN card numbers."""

    PATTERNS = [
        Pattern(
            name="pan_card",
            regex=r'\b[A-Z]{5}[0-9]{4}[A-Z]\b',
            score=0.75,
        )
    ]
    CONTEXT = ["pan", "permanent", "account", "income", "tax"]

    def __init__(self):
        super().__init__(
            supported_entity="PAN_CARD",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )

class AadhaarRecognizer(PatternRecognizer):
    """Detects Indian Aadhaar UID card numbers."""

    PATTERNS = [
        Pattern(
            name="aadhaar_number",
            regex=r'\b[2-9]{1}[0-9]{3}\s?[0-9]{4}\s?[0-9]{4}\b',
            score=0.4,
        )
    ]
    CONTEXT = ["aadhaar", "aadhar", "uid", "unique", "identification"]

    def __init__(self):
        super().__init__(
            supported_entity="AADHAAR_NUMBER",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )

class BankAccountRecognizer(PatternRecognizer):
    """Detects Indian bank account numbers (needs context)."""

    PATTERNS = [
        Pattern(
            name="bank_account_number",
            regex=r'\b[0-9]{9,18}\b',
            score=0.3,
        )
    ]
    CONTEXT = ["account", "acc", "bank", "saving", "savings", "current", "ifsc", "micr"]

    def __init__(self):
        super().__init__(
            supported_entity="BANK_ACCOUNT_NUMBER",
            patterns=self.PATTERNS,
            context=self.CONTEXT,
        )
