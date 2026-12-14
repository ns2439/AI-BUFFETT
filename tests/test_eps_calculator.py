"""Tests for safe basic EPS calculation using fictional data only."""

import unittest

from dataclasses import replace
from decimal import Decimal

from financial_data.base import PeriodType, ProfitPeriodBasis
from financial_data.eps_calculator import (
    EPSCalculationError,
    calculate_basic_eps,
)
from test_financial_data import fictional_record


class EPSCalculatorTests(unittest.TestCase):

    def test_calculates_basic_eps(self):
        record = fictional_record()

        result = calculate_basic_eps(record)

        self.assertEqual(result.eps, Decimal("25"))
        self.assertEqual(result.currency, "JPY")
        self.assertEqual(result.profit_amount, Decimal("1250000"))
        self.assertEqual(result.average_shares, Decimal("50000"))
        self.assertEqual(result.period, record.period)
        self.assertEqual(
            result.profit_period_basis,
            ProfitPeriodBasis.DISCRETE,
        )

    def test_rejects_invalid_record(self):
        record = fictional_record()
        invalid_record = replace(
            record,
            profit=replace(record.profit, period_basis=None),
        )

        with self.assertRaises(EPSCalculationError):
            calculate_basic_eps(invalid_record)

    def test_calculates_basic_eps_from_half_year_ytd_profit(self):
        record = fictional_record()
        half_year_period = replace(
            record.period,
            period_type=PeriodType.HALF_YEAR,
        )
        ytd_record = replace(
            record,
            period=half_year_period,
            profit=replace(
                record.profit,
                period=half_year_period,
                period_basis=ProfitPeriodBasis.YEAR_TO_DATE,
            ),
            average_shares=replace(
                record.average_shares,
                period=half_year_period,
            ),
            reported_basic_eps=replace(
                record.reported_basic_eps,
                period=half_year_period,
            ),
            diluted_eps=replace(
                record.diluted_eps,
                period=half_year_period,
            ),
        )

        result = calculate_basic_eps(ytd_record)

        self.assertEqual(result.eps, Decimal("25"))
        self.assertEqual(
            result.profit_period_basis,
            ProfitPeriodBasis.YEAR_TO_DATE,
        )

    def test_rejects_period_mismatch(self):
        record = fictional_record()
        different_period = replace(
            record.period,
            end_date=record.period.end_date.replace(day=30),
        )
        mismatched_record = replace(
            record,
            period=different_period,
        )

        with self.assertRaises(EPSCalculationError):
            calculate_basic_eps(mismatched_record)


    def test_preserves_fractional_eps_precision(self):
        record = fictional_record()
        fractional_record = replace(
            record,
            profit=replace(
                record.profit,
                amount=Decimal("1000"),
            ),
            average_shares=replace(
                record.average_shares,
                amount=Decimal("300"),
            ),
        )

        result = calculate_basic_eps(fractional_record)

        self.assertEqual(
            result.eps,
            Decimal("1000") / Decimal("300"),
        )



    def test_calculates_negative_eps_for_loss_making_company(self):
        record = fictional_record()
        loss_record = replace(
            record,
            profit=replace(
                record.profit,
                amount=Decimal("-1250000"),
            ),
        )

        result = calculate_basic_eps(loss_record)

        self.assertEqual(result.eps, Decimal("-25"))

    def test_rejects_zero_average_shares(self):
        record = fictional_record()
        invalid_record = replace(
            record,
            average_shares=replace(
                record.average_shares,
                amount=Decimal("0"),
            ),
        )

        with self.assertRaises(EPSCalculationError):
            calculate_basic_eps(invalid_record)

    def test_rejects_negative_average_shares(self):
        record = fictional_record()
        invalid_record = replace(
            record,
            average_shares=replace(
                record.average_shares,
                amount=Decimal("-300"),
            ),
        )

        with self.assertRaises(EPSCalculationError):
            calculate_basic_eps(invalid_record)



if __name__ == "__main__":
    unittest.main()
