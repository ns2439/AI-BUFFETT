"""Tests for the reviewed EDINET financial-data converter."""

import unittest
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal

from financial_data.edinet_parser import ParsedEdinetFinancials
from financial_data.edinet_converter import (
    EdinetConversionError,
    convert_kioxia_ifrs_annual,
)


def fictional_kioxia_data():
    return ParsedEdinetFinancials(
        company_identifier="E35948",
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
        source_measure_ids={
            "parent_profit": "TEST_PARENT_PROFIT",
            "basic_weighted_average_shares": "TEST_BASIC_SHARES",
            "reported_basic_eps": "TEST_BASIC_EPS",
            "diluted_eps": "TEST_DILUTED_EPS",
        },
    )


class EdinetConverterTests(unittest.TestCase):

    def setUp(self):
        self.published_at = datetime(2026, 6, 24, 11, 15)
        self.retrieved_at = datetime(2026, 12, 14, 19, 0)

    def test_converts_valid_data(self):
        record = convert_kioxia_ifrs_annual(
            fictional_kioxia_data(),
            self.published_at,
            self.retrieved_at,
        )

        self.assertEqual(record.company_identifier, "E35948")
        self.assertEqual(record.accounting_standard, "IFRS")
        self.assertEqual(record.profit.amount, Decimal("1250000"))
        self.assertEqual(
            record.reported_basic_eps.amount,
            Decimal("25.00"),
        )

    def test_rejects_eps_mismatch(self):
        parsed = replace(
            fictional_kioxia_data(),
            reported_basic_eps=Decimal("26.00"),
        )

        with self.assertRaises(EdinetConversionError):
            convert_kioxia_ifrs_annual(
                parsed,
                self.published_at,
                self.retrieved_at,
            )

    def test_rejects_unsupported_company(self):
        parsed = replace(
            fictional_kioxia_data(),
            company_identifier="E00000",
        )

        with self.assertRaises(EdinetConversionError):
            convert_kioxia_ifrs_annual(
                parsed,
                self.published_at,
                self.retrieved_at,
            )

    def test_rejects_missing_source_mapping(self):
        parsed = replace(
            fictional_kioxia_data(),
            source_measure_ids={},
        )

        with self.assertRaises(EdinetConversionError):
            convert_kioxia_ifrs_annual(
                parsed,
                self.published_at,
                self.retrieved_at,
            )


if __name__ == "__main__":
    unittest.main()