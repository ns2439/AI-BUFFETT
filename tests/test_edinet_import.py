"""Tests for safe EDINET document selection."""

import unittest

from financial_data.edinet_import import find_kioxia_annual_documents


class EdinetImportTests(unittest.TestCase):

    def setUp(self):
        self.documents = [
            {
                "edinetCode": "E35948",
                "docTypeCode": "120",
                "docID": "TEST0001",
                "filerName": "キオクシアホールディングス株式会社",
            },
            {
                "edinetCode": "E00000",
                "docTypeCode": "120",
                "docID": "TEST0002",
                "filerName": "架空の別会社",
            },
            {
                "edinetCode": "E35948",
                "docTypeCode": "235",
                "docID": "TEST0003",
                "filerName": "キオクシアホールディングス株式会社",
            },
            {
                "edinetCode": "E35948",
                "docTypeCode": "120",
                "filerName": "キオクシアホールディングス株式会社",
            },
        ]

    def test_selects_only_kioxia_annual_report(self):
        result = find_kioxia_annual_documents(self.documents)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["docID"], "TEST0001")

    def test_excludes_other_companies(self):
        documents = [self.documents[1]]

        result = find_kioxia_annual_documents(documents)

        self.assertEqual(result, [])

    def test_excludes_other_document_types(self):
        documents = [self.documents[2]]

        result = find_kioxia_annual_documents(documents)

        self.assertEqual(result, [])

    def test_excludes_documents_without_document_id(self):
        documents = [self.documents[3]]

        result = find_kioxia_annual_documents(documents)

        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
