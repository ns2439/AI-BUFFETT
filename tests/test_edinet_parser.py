"""Tests for EDINET EPS verification using fictional data only."""

import unittest

from dataclasses import replace
from datetime import date
from decimal import Decimal

from financial_data.edinet_parser import (
    EdinetParseError,
    ParsedEdinetFinancials,
    verify_basic_eps,
)


def fictional_parsed_data():
    return ParsedEdinetFinancials(
        company_identifier="E00000",
        period_start=date(2025, 4, 1),
        period_end=date(2026, 3, 31),
        revenue=Decimal("1000000000"),
        operating_profit=Decimal("100000000"),
        parent_profit=Decimal("1250000"),
        parent_equity=Decimal("500000000"),
        basic_weighted_average_shares=Decimal("50000"),
        diluted_weighted_average_shares=Decimal("52000"),
        reported_basic_eps=Decimal("25.00"),
        diluted_eps=Decimal("24.00"),
        source_document_id="TEST0001",
        source_measure_ids={},
    )


class EdinetEPSVerificationTests(unittest.TestCase):

    def test_accepts_matching_eps(self):
        result = verify_basic_eps(fictional_parsed_data())

        self.assertEqual(result.calculated_basic_eps, Decimal("25.00"))
        self.assertEqual(result.reported_basic_eps, Decimal("25.00"))
        self.assertEqual(result.difference, Decimal("0.00"))
        self.assertTrue(result.is_match)

    def test_detects_eps_mismatch(self):
        parsed = fictional_parsed_data()
        mismatched = replace(
            parsed,
            reported_basic_eps=Decimal("26.00"),
        )

        result = verify_basic_eps(mismatched)

        self.assertEqual(result.calculated_basic_eps, Decimal("25.00"))
        self.assertEqual(result.difference, Decimal("-1.00"))
        self.assertFalse(result.is_match)

    def test_rejects_zero_average_shares(self):
        parsed = fictional_parsed_data()
        invalid = replace(
            parsed,
            basic_weighted_average_shares=Decimal("0"),
        )

        with self.assertRaises(EdinetParseError):
            verify_basic_eps(invalid)


if __name__ == "__main__":
    unittest.main()
