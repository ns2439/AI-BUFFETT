"""Tests use fictional fixtures only; they do not represent real companies."""

import unittest
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal

from financial_data.base import (
    AverageShares,
    ConsolidationScope,
    EPSBasis,
    FinancialDataRecord,
    Market,
    MoneyUnit,
    PerShareUnit,
    PeriodType,
    PerShareValue,
    Profit,
    ProfitMeasure,
    ProfitPeriodBasis,
    ReportingPeriod,
    ShareCountMeasure,
    ShareUnit,
)
from financial_data.data_validator import validate_financial_data


def fictional_record() -> FinancialDataRecord:
    period = ReportingPeriod(
        start_date=date(2025, 4, 1),
        end_date=date(2026, 3, 31),
        period_type=PeriodType.ANNUAL,
    )
    return FinancialDataRecord(
        market=Market.JP,
        company_identifier="TEST-ONLY-JP-001",
        period=period,
        profit=Profit(
            amount=Decimal("1250000"),
            definition="fictional profit attributable to ordinary shareholders",
            currency="JPY",
            unit=MoneyUnit.CURRENCY,
            period=period,
            period_basis=ProfitPeriodBasis.DISCRETE,
            measure=ProfitMeasure.VERIFIED_BASIC_EPS_NUMERATOR,
            source_measure_id="FAKE-PROFIT-TAG",
            source_mapping_verified=True,
            company_identifier="TEST-ONLY-JP-001",
            accounting_standard="TEST-ONLY-GAAP",
            consolidation_scope=ConsolidationScope.CONSOLIDATED,
        ),
        average_shares=AverageShares(
            amount=Decimal("50000"),
            unit=ShareUnit.SHARES,
            period=period,
            measure=ShareCountMeasure.BASIC_WEIGHTED_AVERAGE_COMMON,
            source_measure_id="FAKE-SHARES-TAG",
            company_identifier="TEST-ONLY-JP-001",
            accounting_standard="TEST-ONLY-GAAP",
            consolidation_scope=ConsolidationScope.CONSOLIDATED,
        ),
        accounting_standard="TEST-ONLY-GAAP",
        consolidation_scope=ConsolidationScope.CONSOLIDATED,
        data_source="synthetic-test-fixture",
        source_document_id="FAKE-DOCUMENT-001",
        published_at=datetime(2026, 5, 1, 0, 0),
        retrieved_at=datetime(2026, 5, 2, 0, 0),
        reported_basic_eps=PerShareValue(
            amount=Decimal("25"),
            currency="JPY",
            unit=PerShareUnit.CURRENCY_PER_SHARE,
            basis=EPSBasis.BASIC,
            period=period,
        ),
        diluted_eps=PerShareValue(
            amount=Decimal("24"),
            currency="JPY",
            unit=PerShareUnit.CURRENCY_PER_SHARE,
            basis=EPSBasis.DILUTED,
            period=period,
        ),
    )


class FinancialDataValidatorTests(unittest.TestCase):
    def test_accepts_complete_fictional_record(self):
        record = fictional_record()
        result = validate_financial_data(record)

        self.assertTrue(result.is_valid)
        self.assertEqual(result.errors, ())
        self.assertEqual(result.warnings, ())
        self.assertEqual(
            result.normalized_profit.amount,
            Decimal("1250000"),
        )
        self.assertEqual(
            result.normalized_average_shares.amount,
            Decimal("50000"),
        )
        self.assertEqual(
            result.normalized_profit.unit,
            MoneyUnit.CURRENCY,
        )
        self.assertEqual(
            result.normalized_average_shares.unit,
            ShareUnit.SHARES,
        )
        self.assertEqual(record.profit.amount, Decimal("1250000"))
        self.assertEqual(record.profit.unit, MoneyUnit.CURRENCY)

    def test_accepts_year_to_date_profit_period_basis(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(
                record.profit,
                period_basis=ProfitPeriodBasis.YEAR_TO_DATE,
            ),
        )

        result = validate_financial_data(record)

        self.assertTrue(result.is_valid)
        self.assertEqual(result.errors, ())

    def test_rejects_missing_profit_period_basis(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(record.profit, period_basis=None),
        )

        result = validate_financial_data(record)
        issue_codes = {issue.code for issue in result.errors}

        self.assertFalse(result.is_valid)
        self.assertIn("profit_period_basis_missing", issue_codes)

    def test_rejects_invalid_profit_period_basis(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(record.profit, period_basis="cumulative"),
        )

        result = validate_financial_data(record)
        issue_codes = {issue.code for issue in result.errors}

        self.assertFalse(result.is_valid)
        self.assertIn("profit_period_basis_missing", issue_codes)

    def test_accepts_complete_fictional_us_record(self):
        record = fictional_record()
        record = replace(
            record,
            market=Market.US,
            company_identifier="TEST-ONLY-US-001",
            profit=replace(
                record.profit,
                currency="USD",
                company_identifier="TEST-ONLY-US-001",
            ),
            average_shares=replace(
                record.average_shares,
                company_identifier="TEST-ONLY-US-001",
            ),
            data_source="synthetic-sec-fixture",
            reported_basic_eps=replace(
                record.reported_basic_eps,
                currency="USD",
            ),
            diluted_eps=replace(record.diluted_eps, currency="USD"),
        )

        result = validate_financial_data(record)

        self.assertTrue(result.is_valid)
        self.assertEqual(result.errors, ())

    def test_reports_missing_facts_without_filling_them(self):
        record = fictional_record()
        incomplete_profit = replace(record.profit, amount=None)
        record = replace(
            record,
            period=None,
            profit=incomplete_profit,
            average_shares=None,
            data_source=None,
            source_document_id=None,
            retrieved_at=None,
        )

        result = validate_financial_data(record)
        issue_codes = {issue.code for issue in result.errors}

        self.assertFalse(result.is_valid)
        self.assertIn("record_period_missing", issue_codes)
        self.assertIn("profit_amount_invalid", issue_codes)
        self.assertIn("average_shares_missing", issue_codes)
        self.assertIn("data_source_missing", issue_codes)
        self.assertIn("source_document_id_missing", issue_codes)
        self.assertIn("retrieved_at_missing", issue_codes)
        self.assertIsNone(record.profit.amount)
        self.assertIsNone(record.average_shares)

    def test_rejects_mismatched_profit_and_share_periods(self):
        record = fictional_record()
        mismatched_period = replace(
            record.period,
            start_date=date(2025, 1, 1),
            end_date=date(2025, 12, 31),
            period_type=PeriodType.ANNUAL,
        )
        record = replace(
            record,
            average_shares=replace(
                record.average_shares,
                period=mismatched_period,
            ),
        )

        issue_codes = {
            issue.code for issue in validate_financial_data(record).errors
        }

        self.assertIn("profit_shares_period_mismatch", issue_codes)
        self.assertIn("average_shares_record_period_mismatch", issue_codes)

    def test_rejects_unit_dimension_mismatch(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(record.profit, unit=ShareUnit.SHARES),
        )

        issue_codes = {
            issue.code for issue in validate_financial_data(record).errors
        }

        self.assertIn("profit_unit_invalid", issue_codes)

    def test_normalizes_mixed_money_and_share_scales(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(
                record.profit,
                amount=Decimal("1250"),
                unit=MoneyUnit.THOUSAND_CURRENCY,
            ),
            average_shares=replace(
                record.average_shares,
                amount=Decimal("0.05"),
                unit=ShareUnit.MILLION_SHARES,
            ),
        )

        result = validate_financial_data(record)

        self.assertTrue(result.is_valid)
        self.assertEqual(
            result.normalized_profit.amount,
            Decimal("1250000"),
        )
        self.assertEqual(
            result.normalized_average_shares.amount,
            Decimal("50000"),
        )
        self.assertEqual(
            result.normalized_profit.amount
            / result.normalized_average_shares.amount,
            Decimal("25"),
        )
        self.assertEqual(
            result.normalized_profit.source_amount,
            Decimal("1250"),
        )
        self.assertEqual(
            result.normalized_profit.source_unit,
            MoneyUnit.THOUSAND_CURRENCY,
        )
        self.assertEqual(
            result.normalized_average_shares.source_amount,
            Decimal("0.05"),
        )
        self.assertEqual(
            result.normalized_average_shares.source_unit,
            ShareUnit.MILLION_SHARES,
        )
        self.assertEqual(record.profit.amount, Decimal("1250"))
        self.assertEqual(record.average_shares.amount, Decimal("0.05"))

    def test_converts_each_supported_money_scale(self):
        cases = (
            (MoneyUnit.CURRENCY, Decimal("2"), Decimal("2")),
            (MoneyUnit.THOUSAND_CURRENCY, Decimal("2"), Decimal("2000")),
            (MoneyUnit.MILLION_CURRENCY, Decimal("2"), Decimal("2000000")),
            (
                MoneyUnit.BILLION_CURRENCY,
                Decimal("2"),
                Decimal("2000000000"),
            ),
        )
        for unit, amount, expected in cases:
            with self.subTest(unit=unit):
                record = fictional_record()
                record = replace(
                    record,
                    profit=replace(record.profit, amount=amount, unit=unit),
                )

                result = validate_financial_data(record)

                self.assertTrue(result.is_valid)
                self.assertEqual(result.normalized_profit.amount, expected)

    def test_converts_each_supported_share_scale(self):
        cases = (
            (ShareUnit.SHARES, Decimal("2"), Decimal("2")),
            (ShareUnit.THOUSAND_SHARES, Decimal("2"), Decimal("2000")),
            (ShareUnit.MILLION_SHARES, Decimal("2"), Decimal("2000000")),
            (
                ShareUnit.BILLION_SHARES,
                Decimal("2"),
                Decimal("2000000000"),
            ),
        )
        for unit, amount, expected in cases:
            with self.subTest(unit=unit):
                record = fictional_record()
                record = replace(
                    record,
                    average_shares=replace(
                        record.average_shares,
                        amount=amount,
                        unit=unit,
                    ),
                )

                result = validate_financial_data(record)

                self.assertTrue(result.is_valid)
                self.assertEqual(
                    result.normalized_average_shares.amount,
                    expected,
                )

    def test_rejects_unsupported_and_missing_scales(self):
        record = fictional_record()
        unsupported_profit = replace(
            record,
            profit=replace(record.profit, unit="trillion_currency"),
        )
        missing_profit_scale = replace(
            record,
            profit=replace(record.profit, unit=None),
        )
        missing_share_scale = replace(
            record,
            average_shares=replace(record.average_shares, unit=None),
        )
        cases = (
            (unsupported_profit, "profit_not_convertible"),
            (missing_profit_scale, "profit_not_convertible"),
            (missing_share_scale, "average_shares_not_convertible"),
        )

        for record, expected_code in cases:
            with self.subTest(expected_code=expected_code):
                result = validate_financial_data(record)
                issue_codes = {issue.code for issue in result.errors}

                self.assertFalse(result.is_valid)
                self.assertIn(expected_code, issue_codes)
                self.assertIsNone(result.normalized_profit)
                self.assertIsNone(result.normalized_average_shares)

    def test_scale_conversion_preserves_large_decimal_precision(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(
                record.profit,
                amount=Decimal("123456789012345678901234567890"),
                unit=MoneyUnit.THOUSAND_CURRENCY,
            ),
            average_shares=replace(
                record.average_shares,
                amount=Decimal("123456789012345678901234567890"),
                unit=ShareUnit.THOUSAND_SHARES,
            ),
            reported_basic_eps=replace(
                record.reported_basic_eps,
                amount=Decimal("1"),
            ),
        )

        result = validate_financial_data(record)

        self.assertTrue(result.is_valid)
        self.assertEqual(
            result.normalized_profit.amount,
            Decimal("123456789012345678901234567890000"),
        )
        self.assertEqual(
            result.normalized_average_shares.amount,
            Decimal("123456789012345678901234567890000"),
        )

    def test_rejects_non_finite_values_as_unconvertible(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(record.profit, amount=Decimal("NaN")),
        )

        result = validate_financial_data(record)
        issue_codes = {issue.code for issue in result.errors}

        self.assertFalse(result.is_valid)
        self.assertIn("profit_not_convertible", issue_codes)
        self.assertIsNone(result.normalized_profit)
        self.assertIsNone(result.normalized_average_shares)

    def test_rejects_values_that_overflow_during_scale_conversion(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(
                record.profit,
                amount=Decimal("1e999999"),
                unit=MoneyUnit.BILLION_CURRENCY,
            ),
        )

        result = validate_financial_data(record)
        issue_codes = {issue.code for issue in result.errors}

        self.assertFalse(result.is_valid)
        self.assertIn("profit_not_convertible", issue_codes)
        self.assertIsNone(result.normalized_profit)
        self.assertIsNone(result.normalized_average_shares)

    def test_rejects_eps_basis_or_currency_mismatch(self):
        record = fictional_record()
        mismatched_basic_eps = replace(
            record.reported_basic_eps,
            basis=EPSBasis.DILUTED,
            currency="USD",
        )
        record = replace(record, reported_basic_eps=mismatched_basic_eps)

        issue_codes = {
            issue.code for issue in validate_financial_data(record).errors
        }

        self.assertIn("reported_basic_eps_basis_mismatch", issue_codes)
        self.assertIn("reported_basic_eps_currency_mismatch", issue_codes)



class EPSEligibilityNegativeTests(unittest.TestCase):
    """基本EPSに不適格なデータを拒否できることを確認する。"""

    def assert_rejected(self, record, expected_code):
        result = validate_financial_data(record)
        codes = {issue.code for issue in result.errors}

        self.assertFalse(result.is_valid)
        self.assertIn(expected_code, codes)
        self.assertIsNone(result.normalized_profit)
        self.assertIsNone(result.normalized_average_shares)

    def test_rejects_unverified_profit_measure(self):
        from dataclasses import replace

        record = fictional_record()
        profit = replace(record.profit, measure=ProfitMeasure.UNKNOWN)
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_measure_not_verified_basic_eps_numerator",
        )

    def test_rejects_unverified_profit_source_mapping(self):
        from dataclasses import replace

        record = fictional_record()
        profit = replace(record.profit, source_mapping_verified=False)
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_source_mapping_not_verified",
        )

    def test_rejects_non_basic_average_shares_measure(self):
        from dataclasses import replace

        record = fictional_record()
        shares = replace(
            record.average_shares,
            measure=ShareCountMeasure.PERIOD_END_ISSUED,
        )
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_measure_not_basic_weighted_average",
        )

    def test_rejects_profit_company_mismatch(self):
        from dataclasses import replace

        record = fictional_record()
        profit = replace(record.profit, company_identifier="OTHER-COMPANY")
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_company_mismatch",
        )

    def test_rejects_profit_accounting_standard_mismatch(self):
        from dataclasses import replace

        record = fictional_record()
        profit = replace(record.profit, accounting_standard="OTHER-GAAP")
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_record_accounting_standard_mismatch",
        )

    def test_rejects_profit_consolidation_scope_mismatch(self):
        from dataclasses import replace

        record = fictional_record()
        profit = replace(
            record.profit,
            consolidation_scope=ConsolidationScope.STANDALONE,
        )
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_record_consolidation_scope_mismatch",
        )


class AverageSharesMetadataNegativeTests(unittest.TestCase):
    """平均株式数のメタデータ不一致を拒否する。"""

    def assert_rejected(self, record, expected_code):
        result = validate_financial_data(record)
        codes = {issue.code for issue in result.errors}

        self.assertFalse(result.is_valid)
        self.assertIn(expected_code, codes)
        self.assertIsNone(result.normalized_profit)
        self.assertIsNone(result.normalized_average_shares)

    def test_rejects_average_shares_company_mismatch(self):
        from dataclasses import replace
        record = fictional_record()
        shares = replace(record.average_shares, company_identifier="OTHER-COMPANY")
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_company_mismatch",
        )

    def test_rejects_average_shares_accounting_standard_mismatch(self):
        from dataclasses import replace
        record = fictional_record()
        shares = replace(record.average_shares, accounting_standard="OTHER-GAAP")
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_record_accounting_standard_mismatch",
        )

    def test_rejects_average_shares_consolidation_scope_mismatch(self):
        from dataclasses import replace
        record = fictional_record()
        shares = replace(
            record.average_shares,
            consolidation_scope=ConsolidationScope.STANDALONE,
        )
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_record_consolidation_scope_mismatch",
        )



class RecordMetadataNegativeTests(unittest.TestCase):
    """企業全体の必須メタデータ欠落を拒否する。"""

    def assert_rejected(self, record, expected_code):
        result = validate_financial_data(record)
        codes = {issue.code for issue in result.errors}
        self.assertFalse(result.is_valid)
        self.assertIn(expected_code, codes)
        self.assertIsNone(result.normalized_profit)
        self.assertIsNone(result.normalized_average_shares)

    def test_rejects_missing_record_accounting_standard(self):
        record = fictional_record()
        self.assert_rejected(
            replace(record, accounting_standard=None),
            "accounting_standard_missing",
        )

    def test_rejects_missing_record_consolidation_scope(self):
        record = fictional_record()
        self.assert_rejected(
            replace(record, consolidation_scope=None),
            "consolidation_scope_missing",
        )




class SourceMetadataNegativeTests(unittest.TestCase):
    """利益と平均株式数の出典項目ID欠落を拒否する。"""

    def assert_rejected(self, record, expected_code):
        result = validate_financial_data(record)
        codes = {issue.code for issue in result.errors}
        self.assertFalse(result.is_valid)
        self.assertIn(expected_code, codes)
        self.assertIsNone(result.normalized_profit)
        self.assertIsNone(result.normalized_average_shares)

    def test_rejects_missing_profit_source_measure_id(self):
        record = fictional_record()
        profit = replace(record.profit, source_measure_id=None)
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_source_measure_id_missing",
        )

    def test_rejects_missing_average_shares_source_measure_id(self):
        record = fictional_record()
        shares = replace(record.average_shares, source_measure_id=None)
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_source_measure_id_missing",
        )




class ComponentMetadataMissingTests(unittest.TestCase):
    """利益・平均株式数の必須メタデータ欠落を拒否する。"""

    def assert_rejected(self, record, expected_code):
        result = validate_financial_data(record)
        codes = {issue.code for issue in result.errors}
        self.assertFalse(result.is_valid)
        self.assertIn(expected_code, codes)
        self.assertIsNone(result.normalized_profit)
        self.assertIsNone(result.normalized_average_shares)

    def test_rejects_missing_profit_company_identifier(self):
        record = fictional_record()
        profit = replace(record.profit, company_identifier=None)
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_company_identifier_missing",
        )

    def test_rejects_missing_profit_accounting_standard(self):
        record = fictional_record()
        profit = replace(record.profit, accounting_standard=None)
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_accounting_standard_missing",
        )

    def test_rejects_missing_profit_consolidation_scope(self):
        record = fictional_record()
        profit = replace(record.profit, consolidation_scope=None)
        self.assert_rejected(
            replace(record, profit=profit),
            "profit_consolidation_scope_missing",
        )

    def test_rejects_missing_average_shares_company_identifier(self):
        record = fictional_record()
        shares = replace(record.average_shares, company_identifier=None)
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_company_identifier_missing",
        )

    def test_rejects_missing_average_shares_accounting_standard(self):
        record = fictional_record()
        shares = replace(record.average_shares, accounting_standard=None)
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_accounting_standard_missing",
        )

    def test_rejects_missing_average_shares_consolidation_scope(self):
        record = fictional_record()
        shares = replace(record.average_shares, consolidation_scope=None)
        self.assert_rejected(
            replace(record, average_shares=shares),
            "average_shares_consolidation_scope_missing",
        )


if __name__ == "__main__":
    unittest.main()
