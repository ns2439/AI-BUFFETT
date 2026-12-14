"""Deterministic validation for normalized financial records."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from .base import (
    AverageShares,
    ConsolidationScope,
    EPSBasis,
    FinancialDataRecord,
    Market,
    MoneyUnit,
    NormalizedAverageShares,
    NormalizedProfit,
    PerShareUnit,
    PeriodType,
    Profit,
    ProfitMeasure,
    ProfitPeriodBasis,
    ReportingPeriod,
    ShareCountMeasure,
    ShareUnit,
    UnitConversionError,
    normalize_average_shares,
    normalize_profit,
)


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    severity: ValidationSeverity


@dataclass(frozen=True)
class ValidationResult:
    issues: tuple[ValidationIssue, ...]
    normalized_profit: NormalizedProfit | None = None
    normalized_average_shares: NormalizedAverageShares | None = None

    @property
    def errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(
            issue for issue in self.issues
            if issue.severity is ValidationSeverity.ERROR
        )

    @property
    def warnings(self) -> tuple[ValidationIssue, ...]:
        return tuple(
            issue for issue in self.issues
            if issue.severity is ValidationSeverity.WARNING
        )

    @property
    def is_valid(self) -> bool:
        return not self.errors


def _validate_period(
    period: ReportingPeriod | None,
    field_name: str,
    issues: list[ValidationIssue],
) -> None:
    if period is None:
        issues.append(ValidationIssue(
            f"{field_name}_period_missing",
            f"{field_name}の会計期間がありません。",
            ValidationSeverity.ERROR,
        ))
        return

    if not isinstance(period.start_date, date) or isinstance(
        period.start_date, datetime
    ):
        issues.append(ValidationIssue(
            f"{field_name}_period_start_missing",
            f"{field_name}の期間開始日が不明です。",
            ValidationSeverity.ERROR,
        ))
    if not isinstance(period.end_date, date) or isinstance(
        period.end_date, datetime
    ):
        issues.append(ValidationIssue(
            f"{field_name}_period_end_missing",
            f"{field_name}の期間終了日が不明です。",
            ValidationSeverity.ERROR,
        ))
    if period.start_date is not None and period.end_date is not None:
        if (
            isinstance(period.start_date, date)
            and not isinstance(period.start_date, datetime)
            and isinstance(period.end_date, date)
            and not isinstance(period.end_date, datetime)
            and period.start_date > period.end_date
        ):
            issues.append(ValidationIssue(
                f"{field_name}_period_invalid",
                f"{field_name}の開始日が終了日より後です。",
                ValidationSeverity.ERROR,
            ))
    if not isinstance(period.period_type, PeriodType):
        issues.append(ValidationIssue(
            f"{field_name}_period_type_missing",
            f"{field_name}の期間種別が不明です。",
            ValidationSeverity.ERROR,
        ))


def _validate_currency(
    currency: str | None,
    field_name: str,
    issues: list[ValidationIssue],
) -> None:
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        issues.append(ValidationIssue(
            f"{field_name}_currency_missing",
            f"{field_name}の通貨コードが不明または不正です。",
            ValidationSeverity.ERROR,
        ))


def _validate_decimal(
    amount: Decimal | None,
    field_name: str,
    issues: list[ValidationIssue],
) -> None:
    if not isinstance(amount, Decimal) or not amount.is_finite():
        issues.append(ValidationIssue(
            f"{field_name}_amount_invalid",
            f"{field_name}の値が欠損しているか、有限の10進数ではありません。",
            ValidationSeverity.ERROR,
        ))


def _validate_component_metadata(
    component: Profit | AverageShares,
    field_name: str,
    record: FinancialDataRecord,
    issues: list[ValidationIssue],
) -> None:
    if (
        not isinstance(component.source_measure_id, str)
        or not component.source_measure_id.strip()
    ):
        issues.append(ValidationIssue(
            f"{field_name}_source_measure_id_missing",
            f"{field_name}の元資料項目IDがありません。",
            ValidationSeverity.ERROR,
        ))

    if (
        not isinstance(component.company_identifier, str)
        or not component.company_identifier.strip()
    ):
        issues.append(ValidationIssue(
            f"{field_name}_company_identifier_missing",
            f"{field_name}の対象企業が不明です。",
            ValidationSeverity.ERROR,
        ))
    elif (
        isinstance(record.company_identifier, str)
        and component.company_identifier != record.company_identifier
    ):
        issues.append(ValidationIssue(
            f"{field_name}_company_mismatch",
            f"{field_name}の対象企業がレコードと一致しません。",
            ValidationSeverity.ERROR,
        ))

    if (
        not isinstance(component.accounting_standard, str)
        or not component.accounting_standard.strip()
    ):
        issues.append(ValidationIssue(
            f"{field_name}_accounting_standard_missing",
            f"{field_name}の会計基準が不明です。",
            ValidationSeverity.ERROR,
        ))
    elif (
        isinstance(record.accounting_standard, str)
        and record.accounting_standard.strip()
        and component.accounting_standard != record.accounting_standard
    ):
        issues.append(ValidationIssue(
            f"{field_name}_record_accounting_standard_mismatch",
            f"{field_name}の会計基準がレコードと一致しません。",
            ValidationSeverity.ERROR,
        ))

    if not isinstance(component.consolidation_scope, ConsolidationScope):
        issues.append(ValidationIssue(
            f"{field_name}_consolidation_scope_missing",
            f"{field_name}の連結・個別区分が不明です。",
            ValidationSeverity.ERROR,
        ))
    elif (
        isinstance(record.consolidation_scope, ConsolidationScope)
        and component.consolidation_scope is not record.consolidation_scope
    ):
        issues.append(ValidationIssue(
            f"{field_name}_record_consolidation_scope_mismatch",
            f"{field_name}の連結・個別区分がレコードと一致しません。",
            ValidationSeverity.ERROR,
        ))


def _validate_per_share_value(
    value: object,
    field_name: str,
    expected_basis: EPSBasis,
    record: FinancialDataRecord,
    issues: list[ValidationIssue],
) -> None:
    if value is None:
        return

    amount = getattr(value, "amount", None)
    currency = getattr(value, "currency", None)
    unit = getattr(value, "unit", None)
    basis = getattr(value, "basis", None)
    period = getattr(value, "period", None)

    _validate_decimal(amount, field_name, issues)
    _validate_currency(currency, field_name, issues)

    if not isinstance(unit, PerShareUnit):
        issues.append(ValidationIssue(
            f"{field_name}_unit_invalid",
            f"{field_name}の単位が1株当たり金額として不明または不正です。",
            ValidationSeverity.ERROR,
        ))
    if basis is not expected_basis:
        issues.append(ValidationIssue(
            f"{field_name}_basis_mismatch",
            f"{field_name}の基本EPS・希薄化後EPSの区分が不正です。",
            ValidationSeverity.ERROR,
        ))
    if (
        isinstance(currency, str)
        and record.profit is not None
        and isinstance(record.profit.currency, str)
        and currency != record.profit.currency
    ):
        issues.append(ValidationIssue(
            f"{field_name}_currency_mismatch",
            f"{field_name}と利益の通貨が一致しません。",
            ValidationSeverity.ERROR,
        ))

    _validate_period(period, field_name, issues)
    if record.period is not None and period is not None and period != record.period:
        issues.append(ValidationIssue(
            f"{field_name}_period_mismatch",
            f"{field_name}の期間が財務データの対象期間と一致しません。",
            ValidationSeverity.ERROR,
        ))


def validate_financial_data(record: FinancialDataRecord) -> ValidationResult:
    """Report missing, inconsistent, or ambiguous fields without filling them."""
    issues: list[ValidationIssue] = []
    normalized_profit = None
    normalized_average_shares = None

    if not isinstance(record.market, Market):
        issues.append(ValidationIssue(
            "market_missing",
            "市場区分が不明です。",
            ValidationSeverity.ERROR,
        ))
    if not isinstance(record.company_identifier, str) or not record.company_identifier.strip():
        issues.append(ValidationIssue(
            "company_identifier_missing",
            "企業識別子がありません。",
            ValidationSeverity.ERROR,
        ))

    _validate_period(record.period, "record", issues)

    if record.profit is None:
        issues.append(ValidationIssue(
            "profit_missing",
            "基本EPSの分子となる利益がありません。",
            ValidationSeverity.ERROR,
        ))
    else:
        _validate_component_metadata(
            record.profit, "profit", record, issues
        )
        if not isinstance(record.profit.period_basis, ProfitPeriodBasis):
            issues.append(ValidationIssue(
                "profit_period_basis_missing",
                "利益が単独期間の金額か年度累計か不明です。",
                ValidationSeverity.ERROR,
            ))
        if record.profit.measure is not ProfitMeasure.VERIFIED_BASIC_EPS_NUMERATOR:
            issues.append(ValidationIssue(
                "profit_measure_not_verified_basic_eps_numerator",
                "利益の種類が基本EPSの分子として確認されていません。",
                ValidationSeverity.ERROR,
            ))
        if record.profit.source_mapping_verified is not True:
            issues.append(ValidationIssue(
                "profit_source_mapping_not_verified",
                "利益の元資料項目と基本EPS分子の対応付けが確認されていません。",
                ValidationSeverity.ERROR,
            ))
        _validate_decimal(record.profit.amount, "profit", issues)
        if (
            not isinstance(record.profit.definition, str)
            or not record.profit.definition.strip()
        ):
            issues.append(ValidationIssue(
                "profit_definition_missing",
                "利益の定義が不明です。",
                ValidationSeverity.ERROR,
            ))
        _validate_currency(record.profit.currency, "profit", issues)
        if not isinstance(record.profit.unit, MoneyUnit):
            issues.append(ValidationIssue(
                "profit_unit_invalid",
                "利益の金額単位が不明または金額単位ではありません。",
                ValidationSeverity.ERROR,
            ))
        try:
            normalized_profit = normalize_profit(record.profit)
        except UnitConversionError:
            issues.append(ValidationIssue(
                "profit_not_convertible",
                "利益を通貨の基本単位へ正規化できません。",
                ValidationSeverity.ERROR,
            ))
        _validate_period(record.profit.period, "profit", issues)

    if record.average_shares is None:
        issues.append(ValidationIssue(
            "average_shares_missing",
            "基本EPS用の期中平均普通株式数がありません。",
            ValidationSeverity.ERROR,
        ))
    else:
        _validate_component_metadata(
            record.average_shares, "average_shares", record, issues
        )
        if (
            record.average_shares.measure
            is not ShareCountMeasure.BASIC_WEIGHTED_AVERAGE_COMMON
        ):
            issues.append(ValidationIssue(
                "average_shares_measure_not_basic_weighted_average",
                "株式数が基本EPS用の期中平均普通株式数として確認されていません。",
                ValidationSeverity.ERROR,
            ))
        _validate_decimal(record.average_shares.amount, "average_shares", issues)
        if (
            isinstance(record.average_shares.amount, Decimal)
            and record.average_shares.amount.is_finite()
            and record.average_shares.amount <= 0
        ):
            issues.append(ValidationIssue(
                "average_shares_not_positive",
                "期中平均普通株式数は0より大きい必要があります。",
                ValidationSeverity.ERROR,
            ))
        if not isinstance(record.average_shares.unit, ShareUnit):
            issues.append(ValidationIssue(
                "average_shares_unit_invalid",
                "株式数の単位が不明または株式数単位ではありません。",
                ValidationSeverity.ERROR,
            ))
        try:
            normalized_average_shares = normalize_average_shares(
                record.average_shares
            )
        except UnitConversionError:
            issues.append(ValidationIssue(
                "average_shares_not_convertible",
                "期中平均株式数を株の基本単位へ正規化できません。",
                ValidationSeverity.ERROR,
            ))
        _validate_period(record.average_shares.period, "average_shares", issues)

    if (
        record.profit is not None
        and record.average_shares is not None
        and record.profit.period is not None
        and record.average_shares.period is not None
        and record.profit.period != record.average_shares.period
    ):
        issues.append(ValidationIssue(
            "profit_shares_period_mismatch",
            "利益と期中平均株式数の会計期間が一致しません。",
            ValidationSeverity.ERROR,
        ))

    for field_name, component_period in (
        ("profit", record.profit.period if record.profit else None),
        (
            "average_shares",
            record.average_shares.period if record.average_shares else None,
        ),
    ):
        if (
            record.period is not None
            and component_period is not None
            and component_period != record.period
        ):
            issues.append(ValidationIssue(
                f"{field_name}_record_period_mismatch",
                f"{field_name}の期間がレコードの対象期間と一致しません。",
                ValidationSeverity.ERROR,
            ))

    _validate_per_share_value(
        record.reported_basic_eps,
        "reported_basic_eps",
        EPSBasis.BASIC,
        record,
        issues,
    )
    _validate_per_share_value(
        record.diluted_eps,
        "diluted_eps",
        EPSBasis.DILUTED,
        record,
        issues,
    )

    if not isinstance(record.data_source, str) or not record.data_source.strip():
        issues.append(ValidationIssue(
            "data_source_missing",
            "データ取得元がありません。",
            ValidationSeverity.ERROR,
        ))
    if (
        not isinstance(record.source_document_id, str)
        or not record.source_document_id.strip()
    ):
        issues.append(ValidationIssue(
            "source_document_id_missing",
            "元資料の識別子がありません。",
            ValidationSeverity.ERROR,
        ))
    if not isinstance(record.retrieved_at, datetime):
        issues.append(ValidationIssue(
            "retrieved_at_missing",
            "データ取得日時がありません。",
            ValidationSeverity.ERROR,
        ))
    if not isinstance(record.published_at, datetime):
        issues.append(ValidationIssue(
            "published_at_missing",
            "公表日時がありません。",
            ValidationSeverity.WARNING,
        ))
    if (
        not isinstance(record.accounting_standard, str)
        or not record.accounting_standard.strip()
    ):
        issues.append(ValidationIssue(
            "accounting_standard_missing",
            "会計基準が不明です。",
            ValidationSeverity.ERROR,
        ))
    if not isinstance(record.consolidation_scope, ConsolidationScope):
        issues.append(ValidationIssue(
            "consolidation_scope_missing",
            "連結・単体の区分が不明または不正です。",
            ValidationSeverity.ERROR,
        ))

    if any(issue.severity is ValidationSeverity.ERROR for issue in issues):
        normalized_profit = None
        normalized_average_shares = None

    return ValidationResult(
        tuple(issues),
        normalized_profit,
        normalized_average_shares,
    )
