from typing import List
from app.recognizers.recognizer_jwt import JwtTokenRecognizer
from app.recognizers.recognizer_aws import AwsKeyRecognizer, AwsSecretKeyRecognizer
from app.recognizers.recognizer_db import DbConnectionStringRecognizer
from app.recognizers.recognizer_path import InternalPathRecognizer
from app.recognizers.recognizer_india import PanCardRecognizer, AadhaarRecognizer, BankAccountRecognizer

def get_all_custom_recognizers() -> List:
    """Return a list of all custom recognizer instances.

    Includes all 8 custom recognizers for Day 2.
    """
    return [
        JwtTokenRecognizer(),
        AwsKeyRecognizer(),
        AwsSecretKeyRecognizer(),
        DbConnectionStringRecognizer(),
        InternalPathRecognizer(),
        PanCardRecognizer(),
        AadhaarRecognizer(),
        BankAccountRecognizer()
    ]
