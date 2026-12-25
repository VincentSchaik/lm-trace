"""PII detection for the Guardrails page: Presidio (patterns + check digits + spaCy NER), run on this machine.

The guardrail checks a prompt for PII BEFORE the inference model sees it, so the detector is local, separate from
that model, and not generative: it returns each item's type, position and score, and never writes text.

Presidio is optional: uv sync --extra guardrails. Without it, available() is False and the page says how to install it.

Presidio's defaults focus on US identifiers, and its generic patterns clash (a Canadian SIN looks like a phone number).
So this module:
- switches on built-in recognizers that are off by default (Canadian SIN and postal code, US routing number, UK NINO
  and postcode);
- adds pattern recognizers for the other Bedrock types, with a LOW base score that only a context word nearby lifts
  over the threshold (a bare "4821" is not a PIN; "PIN 4821" is);
- keeps only the types that the guardrail asks for, and, where two items overlap, the specific type over a generic one.
"""
import re
import threading
import time

THRESHOLD = 0.4  # the lowest score that counts. Presidio's phone pattern scores 0.4 without context.
BASE = 0.2       # base score of a pattern that needs context: + 0.35 with a context word (Presidio's default) = 0.55

# Presidio entity → the Bedrock-style type that the page uses, and that a mask shows: {NAME}.
TYPES = {
    "PERSON": "NAME", "EMAIL_ADDRESS": "EMAIL", "PHONE_NUMBER": "PHONE", "LOCATION": "ADDRESS", "AGE": "AGE",
    "USERNAME": "USERNAME", "PASSWORD": "PASSWORD", "US_DRIVER_LICENSE": "DRIVER_ID", "VIN": "VEHICLE_IDENTIFICATION_NUMBER",
    "CREDIT_CARD": "CREDIT_DEBIT_CARD_NUMBER", "CVV": "CREDIT_DEBIT_CARD_CVV", "CARD_EXPIRY": "CREDIT_DEBIT_CARD_EXPIRY",
    "PIN": "PIN", "IBAN_CODE": "INTERNATIONAL_BANK_ACCOUNT_NUMBER", "SWIFT_CODE": "SWIFT_CODE",
    "IP_ADDRESS": "IP_ADDRESS", "MAC_ADDRESS": "MAC_ADDRESS", "URL": "URL", "AWS_ACCESS_KEY": "AWS_ACCESS_KEY",
    "US_SSN": "US_SOCIAL_SECURITY_NUMBER", "US_ITIN": "US_INDIVIDUAL_TAX_IDENTIFICATION_NUMBER", "US_PASSPORT": "US_PASSPORT_NUMBER",
    "US_BANK_NUMBER": "US_BANK_ACCOUNT_NUMBER", "ABA_ROUTING_NUMBER": "US_BANK_ROUTING_NUMBER",
    "CA_SIN": "CA_SOCIAL_INSURANCE_NUMBER", "CA_HEALTH_NUMBER": "CA_HEALTH_NUMBER", "CA_POSTAL_CODE": "CA_POSTAL_CODE",
    "UK_NHS": "UK_NATIONAL_HEALTH_SERVICE_NUMBER", "UK_NINO": "UK_NATIONAL_INSURANCE_NUMBER", "UK_POSTCODE": "UK_POSTCODE",
}
# Generic patterns: they lose any overlap with a specific type (a SIN is not a phone number).
WEAK = {"PHONE_NUMBER", "URL", "US_DRIVER_LICENSE", "US_BANK_NUMBER"}

_engine = None
_lock = threading.Lock()


def available():
    try:
        import presidio_analyzer  # noqa: F401
        return True
    except ImportError:
        return False


NOT_INSTALLED = {"error": {"message": "Presidio is not installed. Install it with: uv sync --extra guardrails"}}


def _recognizers():
    from presidio_analyzer import Pattern, PatternRecognizer
    from presidio_analyzer.predefined_recognizers import (AbaRoutingRecognizer, CaPostalCodeRecognizer, CaSinRecognizer,
                                                          UkNinoRecognizer, UkPostcodeRecognizer)
    N, E = r"(?<![\d-])", r"(?![\d-])"  # not part of a longer number: no PIN inside a phone or card number

    def rec(entity, patterns, context, score=BASE):
        # Context words are matched one word at a time: "health card" never matches, "health" does.
        return PatternRecognizer(supported_entity=entity, context=context,
                                 patterns=[Pattern(f"{entity.lower()}_{i}", p, score) for i, p in enumerate(patterns)])
    return [
        rec("CVV", [N + r"\d{3,4}" + E], ["cvv", "cvc", "cvv2", "security", "verification"]),
        rec("PIN", [N + r"\d{4,6}" + E], ["pin"]),
        rec("CARD_EXPIRY", [r"\b(0[1-9]|1[0-2])\s?/\s?(\d{2}|20\d{2})\b"], ["exp", "expiry", "expires", "expiration", "valid"]),
        rec("SWIFT_CODE", [r"\b[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}([A-Z0-9]{3})?\b"], ["swift", "bic"], 0.3),
        rec("CA_HEALTH_NUMBER", [r"\b\d{4}[- ]?\d{3}[- ]?\d{3}(?:[- ]?[A-Z]{2})?\b"], ["health", "ohip", "card"]),
        # The value after the word (Presidio's regex package allows a lookbehind of any length).
        rec("PASSWORD", [r"(?<=\b(?:password|passcode)(?:\s+is)?[:\s]\s*)\S{6,}"], ["password", "passcode"], 0.6),
        rec("USERNAME", [r"(?<=\b(?:username|user name|login)(?:\s+is)?[:\s]\s*)[A-Za-z0-9_.-]{3,}"], ["username", "login"], 0.6),
        rec("AGE", [r"\b\d{1,3}\s+years?\s+old\b", r"(?<=\bage[:\s]\s*)\d{1,3}\b"], ["age", "old"], 0.6),
        rec("AWS_ACCESS_KEY", [r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"], ["aws", "key"], 0.9),
        rec("VIN", [r"\b[A-HJ-NPR-Z0-9]{17}\b"], ["vin", "vehicle"], 0.3),
        # Built in, but off by default.
        CaSinRecognizer(), AbaRoutingRecognizer(), UkNinoRecognizer(),
        CaPostalCodeRecognizer(context=["postal", "postcode", "zip", "address", "live", "street", "canada", "on", "qc", "bc", "ab"]),
        UkPostcodeRecognizer(context=["postcode", "post", "address", "live", "street", "ship", "send", "deliver", "london", "uk"]),
    ]


def engine():
    """The Presidio analyzer with the extra recognizers. The first call loads spaCy (about 1 s)."""
    global _engine
    with _lock:
        if _engine is None:
            from presidio_analyzer import AnalyzerEngine
            e = AnalyzerEngine()
            for r in _recognizers():
                e.registry.add_recognizer(r)
            _engine = e
        return _engine


def supported():
    """The Bedrock-style types this detector can find, in the order of TYPES."""
    have = set(engine().get_supported_entities("en"))
    return [t for p, t in TYPES.items() if p in have]


HOUSE_NUMBER = re.compile(r"(\d{1,5}[A-Za-z]?)\s+$")


def resolve(items, text):
    """items: [(entity, start, end, score)] over the threshold. spaCy often tags "221" and "Baker Street" apart, so a
    place right after a house number starts at the number. Then a place with no number is dropped (a city or province is
    not an address). Where items overlap, the specific type wins, then the higher score, then the longer item."""
    grown = []
    for e, s, en, sc in items:
        m = HOUSE_NUMBER.search(text[max(0, s - 8):s]) if e == "LOCATION" else None
        grown.append((e, s - len(m.group(0)), en, sc) if m else (e, s, en, sc))
    items = [i for i in grown if not (i[0] == "LOCATION" and not any(c.isdigit() for c in text[i[1]:i[2]]))]
    keep = []
    for i in sorted(items, key=lambda i: (i[0] not in WEAK, i[3], i[2] - i[1]), reverse=True):
        if all(i[2] <= k[1] or i[1] >= k[2] for k in keep):
            keep.append(i)
    return sorted(keep, key=lambda i: i[1])


def analyze(text, types=None, threshold=THRESHOLD):
    """Find PII in text. types: Bedrock-style types to look for (None = all). Returns
    {"findings": [{type, start, end, text, score, entity}], "ms": float}."""
    t0 = time.perf_counter()
    want = set(types) if types else set(TYPES.values())
    # All types first, then the overlaps, then the filter: a guardrail that asks only for PHONE must not get a SIN as a phone.
    entities = [p for p in TYPES if p in set(engine().get_supported_entities("en"))]
    found = [(r.entity_type, r.start, r.end, r.score) for r in engine().analyze(text=text, language="en", entities=entities) if r.score >= threshold]
    findings = [{"type": TYPES[e], "start": s, "end": en, "text": text[s:en], "score": round(sc, 2), "entity": e}
                for e, s, en, sc in resolve(found, text) if TYPES[e] in want]
    return {"findings": findings, "ms": round((time.perf_counter() - t0) * 1000, 1)}
