from typing import Dict, List, Set

ENTITY_CATALOG: Dict[str, List[Dict[str, str]]] = {
    "standard_pii": [
        {"entity_type": "PERSON", "description": "Full name of a person", "method": "spacy_ner"},
        {"entity_type": "EMAIL_ADDRESS", "description": "Email address", "method": "regex"},
        {"entity_type": "PHONE_NUMBER", "description": "Phone number", "method": "regex"},
        {"entity_type": "CREDIT_CARD", "description": "Credit/debit card number", "method": "regex_luhn"},
        {"entity_type": "IP_ADDRESS", "description": "IPv4 or IPv6 address", "method": "regex"},
        {"entity_type": "US_SSN", "description": "US Social Security Number", "method": "regex"},
        {"entity_type": "LOCATION", "description": "Geographic location", "method": "spacy_ner"},
        {"entity_type": "DATE_TIME", "description": "Date or time expression", "method": "spacy_ner"},
        {"entity_type": "URL", "description": "Web URL", "method": "regex"},
        {"entity_type": "IBAN_CODE", "description": "International bank account number", "method": "regex_checksum"}
    ],
    "security": [
        {"entity_type": "JWT_TOKEN", "description": "JSON Web Token", "method": "custom_regex"},
        {"entity_type": "AWS_ACCESS_KEY", "description": "AWS IAM access key ID", "method": "custom_regex"},
        {"entity_type": "AWS_SECRET_KEY", "description": "AWS IAM secret access key", "method": "custom_regex_context"},
        {"entity_type": "DB_CONNECTION_STRING", "description": "Database connection URL with credentials", "method": "custom_regex"},
        {"entity_type": "INTERNAL_SERVER_PATH", "description": "Internal Unix server file path", "method": "custom_regex"}
    ],
    "financial_india": [
        {"entity_type": "PAN_CARD", "description": "Indian Permanent Account Number", "method": "custom_regex_context"},
        {"entity_type": "AADHAAR_NUMBER", "description": "Indian Aadhaar UID", "method": "custom_regex_context"},
        {"entity_type": "BANK_ACCOUNT_NUMBER", "description": "Indian bank account number", "method": "custom_regex_context"}
    ]
}

VALID_ENTITIES: Set[str] = {
    item["entity_type"] for group in ENTITY_CATALOG.values() for item in group
}
