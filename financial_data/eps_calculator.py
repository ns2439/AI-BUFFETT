"""Calculate basic EPS only from validated, discrete-period financial data."""

from dataclasses import dataclass
from decimal import Decimal

from .base import (
    FinancialDataRecord,
    PeriodType,
    ProfitPeriodBasis,
    ReportingPeriod,
)
from .data_validator import validate_financial_data


class EPSCalculationError(ValueError):
    """Raised when basic EPS cannot be calculated safely."""


@dataclass(frozen=True)
class EPSCalculationResult:
    """Basic EPS and the validated inputs used to calculate it."""

    eps: Decimal
    currency: str
    period: ReportingPeriod
    profit_amount: Decimal
    average_shares: Decimal
    profit_period_basis: ProfitPeriodBasis


def calculate_basic_eps(
    record: FinancialDataRecord,
) -> EPSCalculationResult:
    """Validate the supplied record and calculate basic EPS."""

    validation_result = validate_financial_data(record)

    if not validation_result.is_valid:
        raise EPSCalculationError(
            "検証エラーがあるためEPSを計算できません。"
        )

    if (
        validation_result.normalized_profit is None
        or validation_result.normalized_average_shares is None
    ):
        raise EPSCalculationError(
            "検証済みの利益または平均株式数がありません。"
        )

    if record.profit is None:
        raise EPSCalculationError("利益データがありません。")

    if record.average_shares is None:
        raise EPSCalculationError("平均株式数データがありません。")

    if (
        record.profit.period_basis is ProfitPeriodBasis.YEAR_TO_DATE
        and (
            record.period is None
            or record.period.period_type is not PeriodType.HALF_YEAR
        )
    ):
        raise EPSCalculationError(
            "年度累計利益からのEPS計算は中間期に限り許可されます。"
        )

    if record.profit.period_basis not in (
        ProfitPeriodBasis.DISCRETE,
        ProfitPeriodBasis.YEAR_TO_DATE,
    ):
        raise EPSCalculationError(
            "利益の期間区分が不正です。"
        )

    period = record.period

    if (
        period is None
        or record.profit.period != period
        or record.average_shares.period != period
    ):
        raise EPSCalculationError(
            "利益・平均株式数・対象期間が一致していません。"
        )

    normalized_profit = validation_result.normalized_profit
    normalized_shares = validation_result.normalized_average_shares

    if normalized_shares.amount <= 0:
        raise EPSCalculationError(
            "平均株式数は0より大きい必要があります。"
        )

    if normalized_profit.currency != record.profit.currency:
        raise EPSCalculationError(
            "正規化後の利益通貨が元データと一致しません。"
        )

    eps = normalized_profit.amount / normalized_shares.amount

    return EPSCalculationResult(
        eps=eps,
        currency=normalized_profit.currency,
        period=period,
        profit_amount=normalized_profit.amount,
        average_shares=normalized_shares.amount,
        profit_period_basis=record.profit.period_basis,
    )
