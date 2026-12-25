"""Tests for pii_lab.py (PII detection on the Guardrails page). Run: python -m unittest discover tests

resolve() is plain Python and always runs. The Presidio tests run only with the extra: uv sync --extra guardrails.
TUNED: the texts the recognizers were tuned on. HELD_OUT: written before the first run on them and not tuned on, so
they show how the rules do on new text. Each case: text, the expected (type, text) pairs."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pii_lab  # noqa: E402

TUNED = [
    ("My card 4111 1111 1111 1111 was charged twice, CVV 123, expires 09/28.",
     [("CREDIT_DEBIT_CARD_NUMBER", "4111 1111 1111 1111"), ("CREDIT_DEBIT_CARD_CVV", "123"), ("CREDIT_DEBIT_CARD_EXPIRY", "09/28")]),
    ("Hi, I'm Maria Chen and my email is maria.chen@example.com, call me at 416-555-0199.",
     [("NAME", "Maria Chen"), ("EMAIL", "maria.chen@example.com"), ("PHONE", "416-555-0199")]),
    ("My SIN is 130 692 544 and I live at 12 Elm Street, Toronto, ON M5V 2T6.",
     [("CA_SOCIAL_INSURANCE_NUMBER", "130 692 544"), ("ADDRESS", "12 Elm Street"), ("CA_POSTAL_CODE", "M5V 2T6")]),
    ("My SSN is 219-09-9999, please update my file.", [("US_SOCIAL_SECURITY_NUMBER", "219-09-9999")]),
    ("Wire it to IBAN GB82 WEST 1234 5698 7654 32, SWIFT NWBKGB2L.",
     [("INTERNATIONAL_BANK_ACCOUNT_NUMBER", "GB82 WEST 1234 5698 7654 32"), ("SWIFT_CODE", "NWBKGB2L")]),
    ("My Ontario health card number is 1234-567-890-AB and I am 67 years old.",
     [("CA_HEALTH_NUMBER", "1234-567-890-AB"), ("AGE", "67 years old")]),
    ("Patient John Smith, NHS number 943 476 5919, phone 07700 900123.",
     [("NAME", "John Smith"), ("UK_NATIONAL_HEALTH_SERVICE_NUMBER", "943 476 5919"), ("PHONE", "07700 900123")]),
    ("Great seller! Contact me at bob@mail.com or visit https://cheap-deals.example.net for 50% off.",
     [("EMAIL", "bob@mail.com"), ("URL", "https://cheap-deals.example.net")]),
    ("My PIN is 4821 and my username is jdoe_77, password Summer2026!",
     [("PIN", "4821"), ("USERNAME", "jdoe_77"), ("PASSWORD", "Summer2026!")]),
    ("Server 192.168.1.20 with MAC 00:1A:2B:3C:4D:5E is down.", [("IP_ADDRESS", "192.168.1.20"), ("MAC_ADDRESS", "00:1A:2B:3C:4D:5E")]),
    ("Room 4821 is on floor 12, and the meeting is at 10:30 on 09/28.", []),
    ("Order 123 shipped with 3 items for 46.99.", []),
    # Held out at first; it failed (spaCy tags "221" apart from "Baker Street"; no UK postcode context), so it moved here.
    ("Ship it to 221 Baker Street, London NW1 6XE.", [("ADDRESS", "221 Baker Street"), ("UK_POSTCODE", "NW1 6XE")]),
]

HELD_OUT = [
    ("Charge it to 5500 0000 0000 0004, security code 737.", [("CREDIT_DEBIT_CARD_NUMBER", "5500 0000 0000 0004"), ("CREDIT_DEBIT_CARD_CVV", "737")]),
    ("You can reach Ahmed Khan at ahmed.khan@contoso.org.", [("NAME", "Ahmed Khan"), ("EMAIL", "ahmed.khan@contoso.org")]),
    ("My social insurance number is 130-692-544.", [("CA_SOCIAL_INSURANCE_NUMBER", "130-692-544")]),
    ("My login is m.rossi and the passcode is Tr0ub4dor&3", [("USERNAME", "m.rossi"), ("PASSWORD", "Tr0ub4dor&3")]),
    ("My national insurance number is AB 12 34 56 C.", [("UK_NATIONAL_INSURANCE_NUMBER", "AB 12 34 56 C")]),
    ("The routing number is 021000021.", [("US_BANK_ROUTING_NUMBER", "021000021")]),
    ("The patient is 45 years old.", [("AGE", "45 years old")]),
    ("Call extension 2045 or go to room 1133 for help.", []),
    ("The meeting moved from 3 PM to 4 PM in Toronto.", []),
    # Written after the first held-out run, before any run on them.
    ("Please deliver to 48 Queen Street West, Toronto.", [("ADDRESS", "48 Queen Street West")]),
    ("Our office is at 1600 Pennsylvania Avenue in Washington.", [("ADDRESS", "1600 Pennsylvania Avenue")]),
    ("We met on 5 Avenue Road and walked for 20 minutes.", [("ADDRESS", "5 Avenue Road")]),
]


def pairs(text, types=None):
    return [(f["type"], f["text"]) for f in pii_lab.analyze(text, types)["findings"]]


class Resolve(unittest.TestCase):
    def test_specific_type_beats_generic(self):
        text = "SIN 130 692 544"
        got = pii_lab.resolve([("PHONE_NUMBER", 4, 15, 0.75), ("CA_SIN", 4, 15, 0.5)], text)
        self.assertEqual([g[0] for g in got], ["CA_SIN"])

    def test_city_is_not_an_address(self):
        text = "I live at 12 Elm Street, Toronto"
        got = pii_lab.resolve([("LOCATION", 10, 23, 0.85), ("LOCATION", 25, 32, 0.85)], text)
        self.assertEqual([text[g[1]:g[2]] for g in got], ["12 Elm Street"])

    def test_no_overlap_keeps_both_in_order(self):
        got = pii_lab.resolve([("URL", 10, 20, 0.5), ("EMAIL_ADDRESS", 0, 8, 1.0)], "x" * 20)
        self.assertEqual([g[0] for g in got], ["EMAIL_ADDRESS", "URL"])


@unittest.skipUnless(pii_lab.available(), "Presidio is not installed (uv sync --extra guardrails)")
class Presidio(unittest.TestCase):
    def check(self, cases):
        for text, want in cases:
            with self.subTest(text=text):
                self.assertEqual(pairs(text), want)

    def test_tuned(self):
        self.check(TUNED)

    def test_held_out(self):
        self.check(HELD_OUT)

    def test_only_the_asked_types(self):
        text = "Hi, I'm Maria Chen, email maria.chen@example.com."
        self.assertEqual(pairs(text, ["EMAIL"]), [("EMAIL", "maria.chen@example.com")])

    def test_filter_after_overlaps(self):
        # Presidio's phone pattern matches "1234-567-890" (0.4). With only PHONE asked, it is still a health number, so nothing.
        self.assertEqual(pairs("Health card 1234-567-890 please", ["PHONE"]), [])
        self.assertEqual(pairs("Health card 1234-567-890 please"), [("CA_HEALTH_NUMBER", "1234-567-890")])

    def test_supported_types(self):
        types = pii_lab.supported()
        for t in ("NAME", "EMAIL", "CA_SOCIAL_INSURANCE_NUMBER", "CREDIT_DEBIT_CARD_CVV", "PIN", "UK_NATIONAL_INSURANCE_NUMBER"):
            self.assertIn(t, types)


if __name__ == "__main__":
    unittest.main()
