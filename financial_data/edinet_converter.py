"""Convert reviewed EDINET Kioxia filings into validated financial records."""

from datetime import datetime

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
from financial_data.edinet_parser import (
    ParsedEdinetFinancials,
    verify_basic_eps,
)


class EdinetConversionError(ValueError):
    """Raised when parsed EDINET data cannot safely become a record."""


def convert_kioxia_ifrs_annual(
    parsed: ParsedEdinetFinancials,
    published_at: datetime,
    retrieved_at: datetime,
) -> FinancialDataRecord:
    """Convert the specifically reviewed Kioxia IFRS annual filing."""

    if not isinstance(parsed, ParsedEdinetFinancials):
        raise EdinetConversionError("EDINET解析データの型が不正です。")

    if parsed.company_identifier != "E35948":
        raise EdinetConversionError("未対応の企業識別子です。")

    if not isinstance(published_at, datetime):
        raise EdinetConversionError("書類の公表日時が必要です。")

    if not isinstance(retrieved_at, datetime):
        raise EdinetConversionError("データの取得日時が必要です。")

    required_source_ids = (
        "parent_profit",
        "basic_weighted_average_shares",
        "reported_basic_eps",
        "diluted_eps",
    )
    for key in required_source_ids:
        value = parsed.source_measure_ids.get(key)
        if not isinstance(value, str) or not value.strip():
            raise EdinetConversionError(
                f"元資料の項目識別情報がありません: {key}"
            )

    verification = verify_basic_eps(parsed)
    if not verification.is_match:
        raise EdinetConversionError(
            "基本EPSの照合に失敗しました。"
            f"計算値={verification.calculated_basic_eps}, "
            f"公表値={verification.reported_basic_eps}, "
            f"差額={verification.difference}"
        )

    period = ReportingPeriod(
        start_date=parsed.period_start,
        end_date=parsed.period_end,
        period_type=PeriodType.ANNUAL,
    )

    record = FinancialDataRecord(
        market=Market.JP,
        company_identifier=parsed.company_identifier,
        period=period,
        profit=Profit(
            amount=parsed.parent_profit,
            definition="親会社の所有者に帰属する当期利益",
            currency="JPY",
            unit=MoneyUnit.CURRENCY,
            period=period,
            measure=ProfitMeasure.VERIFIED_BASIC_EPS_NUMERATOR,
            source_measure_id=parsed.source_measure_ids["parent_profit"],
            source_mapping_verified=True,
            company_identifier=parsed.company_identifier,
            accounting_standard="IFRS",
            consolidation_scope=ConsolidationScope.CONSOLIDATED,
            period_basis=ProfitPeriodBasis.DISCRETE,
        ),
        average_shares=AverageShares(
            amount=parsed.basic_weighted_average_shares,
            unit=ShareUnit.SHARES,
            period=period,
            measure=ShareCountMeasure.BASIC_WEIGHTED_AVERAGE_COMMON,
            source_measure_id=parsed.source_measure_ids[
                "basic_weighted_average_shares"
            ],
            company_identifier=parsed.company_identifier,
            accounting_standard="IFRS",
            consolidation_scope=ConsolidationScope.CONSOLIDATED,
        ),
        accounting_standard="IFRS",
        consolidation_scope=ConsolidationScope.CONSOLIDATED,
        data_source="EDINET",
        source_document_id=parsed.source_document_id,
        published_at=published_at,
        retrieved_at=retrieved_at,
        reported_basic_eps=PerShareValue(
            amount=parsed.reported_basic_eps,
            currency="JPY",
            unit=PerShareUnit.CURRENCY_PER_SHARE,
            basis=EPSBasis.BASIC,
            period=period,
        ),
        diluted_eps=PerShareValue(
            amount=parsed.diluted_eps,
            currency="JPY",
            unit=PerShareUnit.CURRENCY_PER_SHARE,
            basis=EPSBasis.DILUTED,
            period=period,
        ),
    )

    validation = validate_financial_data(record)
    if not validation.is_valid:
        messages = [
            f"{issue.code}: {issue.message}"
            for issue in validation.errors
        ]
        raise EdinetConversionError(
            "財務データ検証に失敗しました:\n" + "\n".join(messages)
        )

    return record
