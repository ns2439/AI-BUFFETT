"""Tests for financial record persistence using fictional data only."""

import os
import tempfile
import unittest
from dataclasses import replace
from decimal import Decimal
from unittest.mock import patch

import database
import migrate_financial_records

from financial_data.data_validator import validate_financial_data
from financial_data.repository import FinancialDataRepository
from test_financial_data import fictional_record


class FinancialRepositoryTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(
            self.temp_dir.name,
            "test_financial_records.db",
        )

        with patch.object(database, "DB_NAME", self.db_path):
            database.initialize_db()

        with patch.object(
            migrate_financial_records, "DB_NAME", self.db_path
        ):
            migrate_financial_records.migrate()

        self.repository = FinancialDataRepository(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_fictional_record_is_valid(self):
        record = fictional_record()
        result = validate_financial_data(record)

        self.assertTrue(result.is_valid)
        self.assertEqual(result.errors, ())
        self.assertEqual(result.warnings, ())
    def test_unverified_profit_source_mapping_is_error(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(
                record.profit,
                source_mapping_verified=False,
            ),
        )

        result = validate_financial_data(record)

        self.assertFalse(result.is_valid)
        self.assertIn(
            "profit_source_mapping_not_verified",
            {issue.code for issue in result.errors},
        )
    def test_decimal_precision_is_preserved_in_fixture(self):
        record = fictional_record()

        self.assertEqual(record.profit.amount, Decimal("1250000"))
        self.assertEqual(record.average_shares.amount, Decimal("50000"))
        self.assertEqual(record.reported_basic_eps.amount, Decimal("25"))

    def test_missing_published_at_is_warning_not_error(self):
        record = replace(fictional_record(), published_at=None)
        result = validate_financial_data(record)

        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.errors), 0)
        self.assertIn(
            "published_at_missing",
            {issue.code for issue in result.warnings},
        )

    def test_save_and_restore_record(self):
        record = fictional_record()

        record_id = self.repository.save(record)
        restored = self.repository.get(record_id)

        self.assertEqual(restored, record)
        self.assertEqual(
            restored.average_shares.source_measure_id,
            record.average_shares.source_measure_id,
        )

    def test_decimal_precision_is_preserved_after_restore(self):
        record = fictional_record()
        record = replace(
            record,
            profit=replace(
                record.profit,
                amount=Decimal("1234567.890123456789"),
            ),
            average_shares=replace(
                record.average_shares,
                amount=Decimal("98765.432109876543"),
            ),
        )

        record_id = self.repository.save(record)
        restored = self.repository.get(record_id)

        self.assertEqual(restored.profit.amount, Decimal("1234567.890123456789"))
        self.assertEqual(
            restored.average_shares.amount,
            Decimal("98765.432109876543"),
        )

    def test_list_records_returns_saved_record_summary(self):
        record = fictional_record()
        record_id = self.repository.save(record)

        records = self.repository.list_records()

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], record_id)
        self.assertEqual(
            records[0]["company_identifier"],
            record.company_identifier,
        )
        self.assertEqual(
            records[0]["validation_status"],
            "valid",
        )

    def test_list_records_returns_empty_list(self):
        records = self.repository.list_records()

        self.assertEqual(records, [])
    def test_exists_source_document_returns_true_for_same_document(self):
        record = fictional_record()
        self.repository.save(record)
        self.assertTrue(
            self.repository.exists_source_document(
                record.data_source,
                record.company_identifier,
                record.source_document_id,
            )
        )

    def test_exists_source_document_does_not_match_other_company(self):
        record = fictional_record()
        self.repository.save(record)
        self.assertFalse(
            self.repository.exists_source_document(
                record.data_source,
                "OTHER-COMPANY",
                record.source_document_id,
            )
        )

    def test_exists_source_document_returns_false_when_not_saved(self):
        record = fictional_record()
        self.assertFalse(
            self.repository.exists_source_document(
                record.data_source,
                record.company_identifier,
                record.source_document_id,
            )
        )


if __name__ == "__main__":
    unittest.main()