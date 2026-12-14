
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import financial_data.entry as entry
from test_financial_data import fictional_record


class FinancialEntryTests(unittest.TestCase):

    def test_does_not_save_when_validation_has_errors(self):
        record = fictional_record()

        validation_result = SimpleNamespace(
            issues=[],
            errors=["テスト用の重大なエラー"],
            warnings=[]
        )

        with patch.object(
            entry, "create_record", return_value=record
        ), patch.object(
            entry, "validate_financial_data",
            return_value=validation_result
        ), patch.object(
            entry, "ask_yes_no", return_value=True
        ), patch.object(
            entry, "FinancialDataRepository"
        ) as repository_class:

            entry.run_entry()

            repository_class.assert_not_called()


    def test_saves_when_warnings_are_approved(self):
        record = fictional_record()

        validation_result = SimpleNamespace(
            issues=[],
            errors=[],
            warnings=["テスト用の警告"]
        )

        with patch.object(
            entry, "create_record", return_value=record
        ), patch.object(
            entry, "validate_financial_data",
            return_value=validation_result
        ), patch.object(
            entry, "ask_yes_no", side_effect=[True, True, True]
        ), patch.object(
            entry, "FinancialDataRepository"
        ) as repository_class:

            repository_class.return_value.save.return_value = 123
            repository_class.return_value.get.return_value = record
            repository_class.return_value.get_validation_info.return_value = {
                "status": "valid_with_warnings",
                "issues": ["テスト用の警告"]
            }

            entry.run_entry()

            repository_class.return_value.save.assert_called_once_with(record)

    def test_does_not_save_when_warnings_are_rejected(self):
        record = fictional_record()

        validation_result = SimpleNamespace(
            issues=[],
            errors=[],
            warnings=["テスト用の警告"]
        )

        with patch.object(
            entry, "create_record", return_value=record
        ), patch.object(
            entry, "validate_financial_data",
            return_value=validation_result
        ), patch.object(
            entry, "ask_yes_no", side_effect=[True, False]
        ), patch.object(
            entry, "FinancialDataRepository"
        ) as repository_class:

            entry.run_entry()

            repository_class.assert_not_called()

if __name__ == "__main__":
    unittest.main()
