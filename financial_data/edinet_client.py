"""EDINET API v2 client using only the Python standard library."""

import io
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import zipfile

from datetime import date


class EdinetAPIError(Exception):
    """Raised when an EDINET API request fails."""


class EdinetClient:
    BASE_URL = "https://api.edinet-fsa.go.jp/api/v2"
    DEFAULT_TIMEOUT = 60

    def __init__(self, api_key=None, timeout=DEFAULT_TIMEOUT):
        self.api_key = api_key or os.environ.get("EDINET_API_KEY")
        self.timeout = timeout

        if not self.api_key:
            raise EdinetAPIError(
                "環境変数 EDINET_API_KEY が設定されていません。"
            )

    def _request(self, endpoint, params):
        query = dict(params)
        query["Subscription-Key"] = self.api_key
        url = (
            f"{self.BASE_URL}/{endpoint}?"
            f"{urllib.parse.urlencode(query)}"
        )
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "AI-BUFFETT/1.0"},
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.timeout
            ) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            raise EdinetAPIError(
                f"EDINET APIのHTTPエラーです（HTTP {error.code}）。"
            ) from None
        except urllib.error.URLError:
            raise EdinetAPIError(
                "EDINET APIに接続できませんでした。"
            ) from None
        except TimeoutError:
            raise EdinetAPIError(
                "EDINET APIへの接続がタイムアウトしました。"
            ) from None

    def list_documents(self, target_date):
        """Retrieve submitted documents for one date."""
        if isinstance(target_date, date):
            date_text = target_date.isoformat()
        else:
            date_text = str(target_date)

        try:
            parsed_date = date.fromisoformat(date_text)
        except ValueError:
            raise ValueError(
                "日付は YYYY-MM-DD 形式で指定してください。"
            ) from None

        raw = self._request(
            "documents.json",
            {"date": parsed_date.isoformat(), "type": "2"},
        )

        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise EdinetAPIError(
                "EDINETの書類一覧をJSONとして読み取れませんでした。"
            ) from None

        metadata = payload.get("metadata", {})
        if metadata.get("status") != "200":
            raise EdinetAPIError(
                "EDINETが正常な結果を返しませんでした。"
            )

        results = payload.get("results")
        if not isinstance(results, list):
            raise EdinetAPIError(
                "EDINETの書類一覧の形式が想定と異なります。"
            )

        return results

    def download_document(self, document_id):
        """Download an EDINET document as an in-memory ZIP archive."""
        if not isinstance(document_id, str) or not re.fullmatch(
            r"[A-Za-z0-9]{8}", document_id
        ):
            raise ValueError("書類IDの形式が正しくありません。")

        raw = self._request(
            f"documents/{document_id}",
            {"type": "1"},
        )

        archive = io.BytesIO(raw)
        if not zipfile.is_zipfile(archive):
            raise EdinetAPIError(
                "取得したデータは有効なZIPファイルではありません。"
            )

        archive.seek(0)
        return archive
