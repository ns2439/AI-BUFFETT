"""SQLite repository for FinancialDataRecord."""

import json
import sqlite3

from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from financial_data.base import (
    AverageShares,
    ConsolidationScope,
    EPSBasis,
    FinancialDataRecord,
    Market,
    MoneyUnit,
    PerShareUnit,
    PerShareValue,
    PeriodType,
    Profit,
    ProfitMeasure,
    ProfitPeriodBasis,
    ReportingPeriod,
    ShareCountMeasure,
    ShareUnit,
)
from financial_data.data_validator import validate_financial_data


def _value(item):
    return item.value if isinstance(item, Enum) else item


def _date_text(item):
    return item.isoformat() if item is not None else None


def _decimal_text(item):
    return str(item) if item is not None else None


def _period_values(prefix, period):
    return {
        f"{prefix}_present": int(period is not None),
        f"{prefix}_start_date": (
            _date_text(period.start_date) if period else None
        ),
        f"{prefix}_end_date": (
            _date_text(period.end_date) if period else None
        ),
        f"{prefix}_type": (
            _value(period.period_type) if period else None
        ),
    }


def _restore_period(row, prefix):
    if not row[f"{prefix}_present"]:
        return None

    start = row[f"{prefix}_start_date"]
    end = row[f"{prefix}_end_date"]
    period_type = row[f"{prefix}_type"]

    return ReportingPeriod(
        start_date=date.fromisoformat(start) if start else None,
        end_date=date.fromisoformat(end) if end else None,
        period_type=PeriodType(period_type) if period_type else None,
    )


def _restore_decimal(value):
    return Decimal(value) if value is not None else None


def _restore_enum(enum_type, value):
    return enum_type(value) if value is not None else None


class FinancialDataRepository:
    """Save and restore FinancialDataRecord objects using SQLite."""

    REQUIRED_COLUMNS = {
        "market", "company_identifier",
        "period_start_date", "period_end_date", "period_type",
        "profit_amount", "profit_definition", "profit_currency",
        "profit_unit", "profit_measure", "profit_period_basis",
        "profit_source_measure_id", "profit_source_mapping_verified",
        "average_shares_amount", "average_shares_unit",
        "average_shares_measure", "average_shares_source_measure_id", "accounting_standard",
        "consolidation_scope", "data_source", "source_document_id",
        "published_at", "retrieved_at", "reported_basic_eps",
        "diluted_eps", "validation_status", "validation_issues",
        "record_period_present", "profit_present",
        "profit_company_identifier", "profit_accounting_standard",
        "profit_consolidation_scope", "profit_period_present",
        "profit_period_start_date", "profit_period_end_date",
        "profit_period_type", "average_shares_present",
        "average_shares_company_identifier",
        "average_shares_accounting_standard",
        "average_shares_consolidation_scope",
        "average_shares_period_present",
        "average_shares_period_start_date",
        "average_shares_period_end_date",
        "average_shares_period_type", "reported_basic_eps_present",
        "reported_basic_eps_currency", "reported_basic_eps_unit",
        "reported_basic_eps_basis",
        "reported_basic_eps_period_present",
        "reported_basic_eps_period_start_date",
        "reported_basic_eps_period_end_date",
        "reported_basic_eps_period_type", "diluted_eps_present",
        "diluted_eps_currency", "diluted_eps_unit",
        "diluted_eps_basis", "diluted_eps_period_present",
        "diluted_eps_period_start_date",
        "diluted_eps_period_end_date", "diluted_eps_period_type",
    }

    def __init__(self, db_path):
        self.db_path = str(db_path)
        self._check_schema()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _check_schema(self):
        with self._connect() as conn:
            columns = {
                row[1]
                for row in conn.execute(
                    "PRAGMA table_info(financial_records)"
                ).fetchall()
            }

        missing = self.REQUIRED_COLUMNS - columns
        if missing:
            raise RuntimeError(
                "financial_records テーブルに必要な列がありません: "
                + ", ".join(sorted(missing))
            )

    def _to_row(self, record):
        profit = record.profit
        shares = record.average_shares
        basic_eps = record.reported_basic_eps
        diluted_eps = record.diluted_eps

        values = {
            "market": _value(record.market),
            "company_identifier": record.company_identifier,
            "period_start_date": (
                _date_text(record.period.start_date)
                if record.period else None
            ),
            "period_end_date": (
                _date_text(record.period.end_date)
                if record.period else None
            ),
            "period_type": (
                _value(record.period.period_type)
                if record.period else None
            ),
            "profit_amount": (
                _decimal_text(profit.amount) if profit else None
            ),
            "profit_definition": profit.definition if profit else None,
            "profit_currency": profit.currency if profit else None,
            "profit_unit": _value(profit.unit) if profit else None,
            "profit_measure": _value(profit.measure) if profit else None,
            "profit_period_basis": (
                _value(profit.period_basis) if profit else None
            ),
            "profit_source_measure_id": (
                profit.source_measure_id if profit else None
            ),
            "profit_source_mapping_verified": (
                int(profit.source_mapping_verified) if profit else None
            ),
            "average_shares_amount": (
                _decimal_text(shares.amount) if shares else None
            ),
            "average_shares_unit": (
                _value(shares.unit) if shares else None
            ),
            "average_shares_measure": (
                _value(shares.measure) if shares else None
            ),
            "average_shares_source_measure_id": (
                shares.source_measure_id if shares else None
            ),
            "accounting_standard": record.accounting_standard,
            "consolidation_scope": _value(record.consolidation_scope),
            "data_source": record.data_source,
            "source_document_id": record.source_document_id,
            "published_at": (
                record.published_at.isoformat()
                if record.published_at else None
            ),
            "retrieved_at": (
                record.retrieved_at.isoformat()
                if record.retrieved_at else None
            ),
            "reported_basic_eps": (
                _decimal_text(basic_eps.amount) if basic_eps else None
            ),
            "diluted_eps": (
                _decimal_text(diluted_eps.amount) if diluted_eps else None
            ),
            "record_period_present": int(record.period is not None),
            "profit_present": int(profit is not None),
            "profit_company_identifier": (
                profit.company_identifier if profit else None
            ),
            "profit_accounting_standard": (
                profit.accounting_standard if profit else None
            ),
            "profit_consolidation_scope": (
                _value(profit.consolidation_scope) if profit else None
            ),
            "average_shares_present": int(shares is not None),
            "average_shares_company_identifier": (
                shares.company_identifier if shares else None
            ),
            "average_shares_accounting_standard": (
                shares.accounting_standard if shares else None
            ),
            "average_shares_consolidation_scope": (
                _value(shares.consolidation_scope) if shares else None
            ),
            "reported_basic_eps_present": int(basic_eps is not None),
            "reported_basic_eps_currency": (
                basic_eps.currency if basic_eps else None
            ),
            "reported_basic_eps_unit": (
                _value(basic_eps.unit) if basic_eps else None
            ),
            "reported_basic_eps_basis": (
                _value(basic_eps.basis) if basic_eps else None
            ),
            "diluted_eps_present": int(diluted_eps is not None),
            "diluted_eps_currency": (
                diluted_eps.currency if diluted_eps else None
            ),
            "diluted_eps_unit": (
                _value(diluted_eps.unit) if diluted_eps else None
            ),
            "diluted_eps_basis": (
                _value(diluted_eps.basis) if diluted_eps else None
            ),
        }

        values.update(_period_values(
            "profit_period", profit.period if profit else None
        ))
        values.update(_period_values(
            "average_shares_period", shares.period if shares else None
        ))
        values.update(_period_values(
            "reported_basic_eps_period",
            basic_eps.period if basic_eps else None,
        ))
        values.update(_period_values(
            "diluted_eps_period",
            diluted_eps.period if diluted_eps else None,
        ))

        result = validate_financial_data(record)
        issues = [
            {
                "code": issue.code,
                "message": issue.message,
                "severity": _value(issue.severity),
            }
            for issue in result.issues
        ]

        if result.errors:
            status = "invalid"
        elif result.warnings:
            status = "warning"
        else:
            status = "valid"

        values["validation_status"] = status
        values["validation_issues"] = json.dumps(
            issues, ensure_ascii=False
        )

        return values

    def exists_source_document(
        self,
        data_source,
        company_identifier,
        source_document_id,
    ):
        """Return whether a source document is already registered."""
        if not data_source or not company_identifier or not source_document_id:
            raise ValueError("Source identification fields must not be empty.")

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT 1
                FROM financial_records
                WHERE data_source = ?
                  AND company_identifier = ?
                  AND source_document_id = ?
                LIMIT 1
                """,
                (data_source, company_identifier, source_document_id),
            ).fetchone()

        return row is not None

    def save(self, record):
        """Insert a record and return its new database ID."""
        values = self._to_row(record)
        columns = list(values.keys())
        placeholders = ", ".join("?" for _ in columns)
        column_sql = ", ".join(columns)

        with self._connect() as conn:
            cursor = conn.execute(
                f"""
                INSERT INTO financial_records ({column_sql})
                VALUES ({placeholders})
                """,
                [values[column] for column in columns],
            )
            return cursor.lastrowid

    def get(self, record_id):
        """Return a restored FinancialDataRecord, or None."""
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM financial_records WHERE id = ?",
                (record_id,),
            ).fetchone()

        if row is None:
            return None

        record_period = (
            ReportingPeriod(
                start_date=(
                    date.fromisoformat(row["period_start_date"])
                    if row["period_start_date"] else None
                ),
                end_date=(
                    date.fromisoformat(row["period_end_date"])
                    if row["period_end_date"] else None
                ),
                period_type=_restore_enum(
                    PeriodType, row["period_type"]
                ),
            )
            if row["record_period_present"] else None
        )

        profit = None
        if row["profit_present"]:
            profit = Profit(
                amount=_restore_decimal(row["profit_amount"]),
                definition=row["profit_definition"],
                currency=row["profit_currency"],
                unit=_restore_enum(MoneyUnit, row["profit_unit"]),
                period=_restore_period(row, "profit_period"),
                measure=_restore_enum(
                    ProfitMeasure, row["profit_measure"]
                ),
                source_measure_id=row["profit_source_measure_id"],
                source_mapping_verified=bool(
                    row["profit_source_mapping_verified"]
                ),
                company_identifier=row["profit_company_identifier"],
                accounting_standard=row["profit_accounting_standard"],
                consolidation_scope=_restore_enum(
                    ConsolidationScope,
                    row["profit_consolidation_scope"],
                ),
                period_basis=_restore_enum(
                    ProfitPeriodBasis, row["profit_period_basis"]
                ),
            )

        shares = None
        if row["average_shares_present"]:
            shares = AverageShares(
                amount=_restore_decimal(row["average_shares_amount"]),
                unit=_restore_enum(
                    ShareUnit, row["average_shares_unit"]
                ),
                period=_restore_period(row, "average_shares_period"),
                measure=_restore_enum(
                    ShareCountMeasure, row["average_shares_measure"]
                ),
                source_measure_id=row["average_shares_source_measure_id"],
                company_identifier=row[
                    "average_shares_company_identifier"
                ],
                accounting_standard=row[
                    "average_shares_accounting_standard"
                ],
                consolidation_scope=_restore_enum(
                    ConsolidationScope,
                    row["average_shares_consolidation_scope"],
                ),
            )

        basic_eps = None
        if row["reported_basic_eps_present"]:
            basic_eps = PerShareValue(
                amount=_restore_decimal(row["reported_basic_eps"]),
                currency=row["reported_basic_eps_currency"],
                unit=_restore_enum(
                    PerShareUnit, row["reported_basic_eps_unit"]
                ),
                basis=_restore_enum(
                    EPSBasis, row["reported_basic_eps_basis"]
                ),
                period=_restore_period(
                    row, "reported_basic_eps_period"
                ),
            )

        diluted_eps = None
        if row["diluted_eps_present"]:
            diluted_eps = PerShareValue(
                amount=_restore_decimal(row["diluted_eps"]),
                currency=row["diluted_eps_currency"],
                unit=_restore_enum(
                    PerShareUnit, row["diluted_eps_unit"]
                ),
                basis=_restore_enum(
                    EPSBasis, row["diluted_eps_basis"]
                ),
                period=_restore_period(row, "diluted_eps_period"),
            )

        return FinancialDataRecord(
            market=_restore_enum(Market, row["market"]),
            company_identifier=row["company_identifier"],
            period=record_period,
            profit=profit,
            average_shares=shares,
            accounting_standard=row["accounting_standard"],
            consolidation_scope=_restore_enum(
                ConsolidationScope, row["consolidation_scope"]
            ),
            data_source=row["data_source"],
            source_document_id=row["source_document_id"],
            published_at=(
                datetime.fromisoformat(row["published_at"])
                if row["published_at"] else None
            ),
            retrieved_at=(
                datetime.fromisoformat(row["retrieved_at"])
                if row["retrieved_at"] else None
            ),
            reported_basic_eps=basic_eps,
            diluted_eps=diluted_eps,
        )

    def get_validation_info(self, record_id):
        """Return stored validation status and issue details."""
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT validation_status, validation_issues
                FROM financial_records
                WHERE id = ?
                """,
                (record_id,),
            ).fetchone()

        if row is None:
            return None

        return {
            "status": row[0],
            "issues": json.loads(row[1] or "[]"),
        }
    def list_records(self):
        """Return a summary of all financial records."""
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                """
                SELECT
                    id,
                    market,
                    company_identifier,
                    period_end_date,
                    validation_status,
                    created_at
                FROM financial_records
                ORDER BY
                    company_identifier,
                    period_end_date DESC,
                    id DESC
                """
            ).fetchall()

        return [dict(row) for row in rows]