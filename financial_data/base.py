"""Shared, source-neutral financial data types for JP and US filings."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, DecimalException, localcontext
from enum import Enum


class Market(str, Enum):
    JP = "JP"
    US = "US"


class PeriodType(str, Enum):
    QUARTERLY = "quarterly"
    HALF_YEAR = "half_year"
    NINE_MONTH = "nine_month"
    ANNUAL = "annual"
    YEAR_TO_DATE = "year_to_date"
    OTHER = "other"


class ConsolidationScope(str, Enum):
    CONSOLIDATED = "consolidated"
    STANDALONE = "standalone"


class ProfitPeriodBasis(str, Enum):
    """Whether profit is for a discrete period or cumulative year-to-date."""

    DISCRETE = "discrete"
    YEAR_TO_DATE = "year_to_date"


class ProfitMeasure(str, Enum):
    """Canonical source meaning; verified numerator requires explicit mapping."""

    VERIFIED_BASIC_EPS_NUMERATOR = "verified_basic_eps_numerator"
    NET_INCOME = "net_income"
    CONSOLIDATED_NET_INCOME = "consolidated_net_income"
    PROFIT_ATTRIBUTABLE_TO_PARENT = "profit_attributable_to_parent"
    UNKNOWN = "unknown"


class ShareCountMeasure(str, Enum):
    """Source meaning of a share count used as an EPS denominator."""

    BASIC_WEIGHTED_AVERAGE_COMMON = "basic_weighted_average_common"
    DILUTED_WEIGHTED_AVERAGE = "diluted_weighted_average"
    PERIOD_END_ISSUED = "period_end_issued"
    UNKNOWN = "unknown"


class MoneyUnit(str, Enum):
    CURRENCY = "currency"
    THOUSAND_CURRENCY = "thousand_currency"
    MILLION_CURRENCY = "million_currency"
    BILLION_CURRENCY = "billion_currency"

    @property
    def multiplier(self) -> Decimal:
        return {
            MoneyUnit.CURRENCY: Decimal("1"),
            MoneyUnit.THOUSAND_CURRENCY: Decimal("1000"),
            MoneyUnit.MILLION_CURRENCY: Decimal("1000000"),
            MoneyUnit.BILLION_CURRENCY: Decimal("1000000000"),
        }[self]


class ShareUnit(str, Enum):
    SHARES = "shares"
    THOUSAND_SHARES = "thousand_shares"
    MILLION_SHARES = "million_shares"
    BILLION_SHARES = "billion_shares"

    @property
    def multiplier(self) -> Decimal:
        return {
            ShareUnit.SHARES: Decimal("1"),
            ShareUnit.THOUSAND_SHARES: Decimal("1000"),
            ShareUnit.MILLION_SHARES: Decimal("1000000"),
            ShareUnit.BILLION_SHARES: Decimal("1000000000"),
        }[self]


class PerShareUnit(str, Enum):
    CURRENCY_PER_SHARE = "currency_per_share"
    SUBUNIT_PER_SHARE = "subunit_per_share"


class EPSBasis(str, Enum):
    BASIC = "basic"
    DILUTED = "diluted"


@dataclass(frozen=True)
class ReportingPeriod:
    start_date: date | None
    end_date: date | None
    period_type: PeriodType | None


@dataclass(frozen=True)
class Profit:
    amount: Decimal | None
    definition: str | None
    currency: str | None
    unit: MoneyUnit | None
    period: ReportingPeriod | None
    measure: ProfitMeasure | None = None
    source_measure_id: str | None = None
    source_mapping_verified: bool = False
    company_identifier: str | None = None
    accounting_standard: str | None = None
    consolidation_scope: ConsolidationScope | None = None

    period_basis: ProfitPeriodBasis | None = None


@dataclass(frozen=True)
class AverageShares:
    amount: Decimal | None
    unit: ShareUnit | None
    period: ReportingPeriod | None
    measure: ShareCountMeasure | None = None
    source_measure_id: str | None = None
    company_identifier: str | None = None
    accounting_standard: str | None = None
    consolidation_scope: ConsolidationScope | None = None


@dataclass(frozen=True)
class NormalizedProfit:
    amount: Decimal
    currency: str
    source_amount: Decimal
    source_unit: MoneyUnit

    @property
    def unit(self) -> MoneyUnit:
        return MoneyUnit.CURRENCY


@dataclass(frozen=True)
class NormalizedAverageShares:
    amount: Decimal
    source_amount: Decimal
    source_unit: ShareUnit

    @property
    def unit(self) -> ShareUnit:
        return ShareUnit.SHARES


@dataclass(frozen=True)
class PerShareValue:
    amount: Decimal | None
    currency: str | None
    unit: PerShareUnit | None
    basis: EPSBasis | None
    period: ReportingPeriod | None


@dataclass(frozen=True)
class FinancialDataRecord:
    market: Market | None
    company_identifier: str | None
    period: ReportingPeriod | None
    profit: Profit | None
    average_shares: AverageShares | None
    accounting_standard: str | None
    consolidation_scope: ConsolidationScope | None
    data_source: str | None
    source_document_id: str | None
    published_at: datetime | None
    retrieved_at: datetime | None
    reported_basic_eps: PerShareValue | None
    diluted_eps: PerShareValue | None


class UnitConversionError(ValueError):
    """Raised when a value cannot be safely converted to its base unit."""


def _apply_scale(amount: Decimal, multiplier: Decimal) -> Decimal:
    try:
        with localcontext() as context:
            context.prec = max(context.prec, len(amount.as_tuple().digits))
            scaled_amount = amount * multiplier
    except DecimalException as error:
        raise UnitConversionError(
            "Scaled amount is outside Decimal limits."
        ) from error
    if not scaled_amount.is_finite():
        raise UnitConversionError("Scaled amount is not finite.")
    return scaled_amount


def normalize_profit(profit: Profit) -> NormalizedProfit:
    if not isinstance(profit.amount, Decimal) or not profit.amount.is_finite():
        raise UnitConversionError("Profit amount must be a finite Decimal.")
    if not isinstance(profit.unit, MoneyUnit):
        raise UnitConversionError("Profit unit or scale is missing or unsupported.")
    if (
        not isinstance(profit.currency, str)
        or not re.fullmatch(r"[A-Z]{3}", profit.currency)
    ):
        raise UnitConversionError("Profit currency code is missing or invalid.")

    return NormalizedProfit(
        amount=_apply_scale(profit.amount, profit.unit.multiplier),
        currency=profit.currency,
        source_amount=profit.amount,
        source_unit=profit.unit,
    )


def normalize_average_shares(
    shares: AverageShares,
) -> NormalizedAverageShares:
    if not isinstance(shares.amount, Decimal) or not shares.amount.is_finite():
        raise UnitConversionError(
            "Average shares amount must be a finite Decimal."
        )
    if shares.amount <= 0:
        raise UnitConversionError("Average shares amount must be positive.")
    if not isinstance(shares.unit, ShareUnit):
        raise UnitConversionError(
            "Average shares unit or scale is missing or unsupported."
        )

    return NormalizedAverageShares(
        amount=_apply_scale(shares.amount, shares.unit.multiplier),
        source_amount=shares.amount,
        source_unit=shares.unit,
    )
