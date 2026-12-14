"""Strict parser for reviewed EDINET IFRS consolidated annual filings."""

import re
import xml.etree.ElementTree as ET

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser


class EdinetParseError(ValueError):
    """Raised when filing data is missing or ambiguous."""


@dataclass(frozen=True)
class ParsedEdinetFinancials:
    company_identifier: str
    period_start: date
    period_end: date
    revenue: Decimal
    operating_profit: Decimal
    parent_profit: Decimal
    parent_equity: Decimal
    basic_weighted_average_shares: Decimal
    diluted_weighted_average_shares: Decimal
    reported_basic_eps: Decimal
    diluted_eps: Decimal
    source_document_id: str
    source_measure_ids: dict


class _Context:
    def __init__(self, context_id, entity, start, end, instant, dimensions):
        self.context_id = context_id
        self.entity = entity
        self.start = start
        self.end = end
        self.instant = instant
        self.dimensions = dimensions


class _TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.cells = []
        self.cell_parts = None
        self.in_row = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.in_row = True
            self.cells = []
        elif tag in ("td", "th") and self.in_row:
            self.cell_parts = []

    def handle_data(self, data):
        if self.cell_parts is not None:
            self.cell_parts.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell_parts is not None:
            value = " ".join("".join(self.cell_parts).split())
            self.cells.append(value)
            self.cell_parts = None
        elif tag == "tr" and self.in_row:
            self.rows.append(self.cells)
            self.in_row = False


# This first version deliberately supports only the reviewed Kioxia IFRS
# consolidated annual-report mapping.
_REVIEWED_TAGS = {
    "revenue": "RevenueIFRSSummaryOfBusinessResults",
    "operating_profit": "OperatingProfitLossIFRSSummaryOfBusinessResults",
    "parent_profit": (
        "ProfitLossAttributableToOwnersOfParentIFRSSummaryOfBusinessResults"
    ),
    "parent_equity": (
        "EquityAttributableToOwnersOfParentIFRSSummaryOfBusinessResults"
    ),
}

_EPS_NOTE_TAG = (
    "NotesEarningsPerShareConsolidatedFinancialStatementsIFRSTextBlock"
)


def _local_name(tag):
    return tag.split("}")[-1]


def _parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise EdinetParseError(f"不正な日付です: {value!r}")


def _read_contexts(root):
    contexts = {}

    for elem in root.iter():
        if _local_name(elem.tag) != "context":
            continue

        context_id = elem.attrib.get("id")
        entity = None
        start = end = instant = None
        dimensions = []

        for child in elem.iter():
            local = _local_name(child.tag)

            if local == "identifier":
                entity = (child.text or "").strip()
            elif local == "startDate":
                start = _parse_date(child.text)
            elif local == "endDate":
                end = _parse_date(child.text)
            elif local == "instant":
                instant = _parse_date(child.text)
            elif local in ("explicitMember", "typedMember"):
                dimensions.append(local)

        if context_id:
            contexts[context_id] = _Context(
                context_id, entity, start, end, instant, dimensions
            )

    return contexts


def _read_units(root):
    units = {}

    for elem in root.iter():
        if _local_name(elem.tag) != "unit":
            continue

        unit_id = elem.attrib.get("id")
        measures = [
            (child.text or "").strip()
            for child in elem.iter()
            if _local_name(child.tag) == "measure"
        ]
        if unit_id:
            units[unit_id] = measures

    return units


def _find_fact(root, contexts, units, tag_name, period_end, instant=False):
    matches = []

    for elem in root.iter():
        if _local_name(elem.tag) != tag_name:
            continue

        context_id = elem.attrib.get("contextRef")
        unit_id = elem.attrib.get("unitRef")
        context = contexts.get(context_id)

        if context is None or context.dimensions:
            continue
        if context.entity != "E35948-000":
            continue
        if instant:
            if context.instant != period_end:
                continue
        else:
            if context.start is None or context.end != period_end:
                continue

        unit_measures = units.get(unit_id, [])
        if (
            len(unit_measures) != 1
            or unit_measures[0].split(":")[-1] != "JPY"
        ):
            continue

        raw = (elem.text or "").strip()
        if not raw:
            continue

        try:
            value = Decimal(raw)
        except InvalidOperation:
            continue

        if not value.is_finite():
            continue

        matches.append((value, context_id, tag_name))

    if len(matches) != 1:
        raise EdinetParseError(
            f"{tag_name}: 対象期間・連結区分・単位が一致する"
            f"数値が一意に決まりません（{len(matches)}件）。"
        )

    return matches[0]


def _parse_table_number(value, label):
    cleaned = value.strip().replace(",", "").replace("，", "")

    if cleaned in ("", "－", "-", "―", "—"):
        raise EdinetParseError(f"EPS注記の「{label}」が欠損しています。")

    try:
        number = Decimal(cleaned)
    except InvalidOperation:
        raise EdinetParseError(
            f"EPS注記の「{label}」を数値に変換できません: {value!r}"
        )

    if not number.is_finite():
        raise EdinetParseError(f"EPS注記の「{label}」が有限値ではありません。")

    return number


def _read_eps_note(root, period_end):
    note = next(
        (
            elem for elem in root.iter()
            if _local_name(elem.tag) == _EPS_NOTE_TAG
        ),
        None,
    )
    if note is None:
        raise EdinetParseError("連結EPS注記が見つかりません。")

    parser = _TableParser()
    parser.feed("".join(note.itertext()))

    header = None
    selected_column = None

    for row in parser.rows:
        joined = " ".join(row)
        if "当連結会計年度" not in joined:
            continue

        for index, cell in enumerate(row):
            dates = re.findall(r"(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日", cell)
            for year, month, day in dates:
                if date(int(year), int(month), int(day)) == period_end:
                    selected_column = index
                    header = row
                    break
            if selected_column is not None:
                break

        if selected_column is not None:
            break

    if selected_column is None:
        raise EdinetParseError(
            "EPS注記の当連結会計年度とXBRLの対象期間が一致しません。"
        )

    wanted = {
        "basic_shares": "普通株式の加重平均株式数（株）",
        "diluted_shares": "希薄化効果の影響調整後（株）",
        "basic_eps": "基本的１株当たり当期利益（円）",
        "diluted_eps": "希薄化後１株当たり当期利益（円）",
    }
    found = {}

    for row in parser.rows:
        if len(row) <= selected_column:
            continue

        label = row[0].strip()
        for key, expected_label in wanted.items():
            if label == expected_label:
                if key in found:
                    raise EdinetParseError(
                        f"EPS注記の「{expected_label}」が重複しています。"
                    )
                found[key] = _parse_table_number(
                    row[selected_column], expected_label
                )

    missing = set(wanted) - set(found)
    if missing:
        raise EdinetParseError(
            "EPS注記に必要な項目がありません: " + ", ".join(sorted(missing))
        )

    return found


def parse_kioxia_ifrs_annual(zip_file, source_document_id):
    """Parse the reviewed Kioxia IFRS consolidated annual-report format."""

    if not re.fullmatch(r"[A-Za-z0-9]{8}", source_document_id or ""):
        raise EdinetParseError("EDINET書類IDの形式が不正です。")

    xbrl_names = [
        name for name in zip_file.namelist()
        if name.startswith("XBRL/PublicDoc/") and name.endswith(".xbrl")
    ]
    if len(xbrl_names) != 1:
        raise EdinetParseError(
            f"PublicDoc内のXBRLが一意ではありません（{len(xbrl_names)}件）。"
        )

    try:
        root = ET.fromstring(zip_file.read(xbrl_names[0]))
    except (ET.ParseError, KeyError) as error:
        raise EdinetParseError("PublicDocのXBRLを解析できません。") from error

    contexts = _read_contexts(root)
    units = _read_units(root)

    annual_contexts = [
        context for context in contexts.values()
        if context.entity == "E35948-000"
        and not context.dimensions
        and context.start is not None
        and context.end is not None
        and context.start.month == 4
        and context.start.day == 1
        and context.end.month == 3
        and context.end.day == 31
    ]
    if not annual_contexts:
        raise EdinetParseError("対象となる連結年次期間が見つかりません。")

    latest_end = max(context.end for context in annual_contexts)
    current_periods = [
        context for context in annual_contexts
        if context.end == latest_end
    ]
    starts = {context.start for context in current_periods}
    if len(starts) != 1:
        raise EdinetParseError("当期の開始日を一意に決定できません。")

    period_start = starts.pop()

    values = {}
    source_ids = {}

    for key, tag_name in _REVIEWED_TAGS.items():
        value, context_id, source_tag = _find_fact(
            root, contexts, units, tag_name, latest_end,
            instant=(key == "parent_equity"),
        )
        values[key] = value
        source_ids[key] = f"{source_tag} [{context_id}]"

    eps = _read_eps_note(root, latest_end)

    return ParsedEdinetFinancials(
        company_identifier="E35948",
        period_start=period_start,
        period_end=latest_end,
        revenue=values["revenue"],
        operating_profit=values["operating_profit"],
        parent_profit=values["parent_profit"],
        parent_equity=values["parent_equity"],
        basic_weighted_average_shares=eps["basic_shares"],
        diluted_weighted_average_shares=eps["diluted_shares"],
        reported_basic_eps=eps["basic_eps"],
        diluted_eps=eps["diluted_eps"],
        source_document_id=source_document_id,
        source_measure_ids={
            **source_ids,
            "basic_weighted_average_shares": (
                f"{_EPS_NOTE_TAG}: 普通株式の加重平均株式数（株）"
            ),
            "diluted_weighted_average_shares": (
                f"{_EPS_NOTE_TAG}: 希薄化効果の影響調整後（株）"
            ),
            "reported_basic_eps": (
                f"{_EPS_NOTE_TAG}: 基本的１株当たり当期利益（円）"
            ),
            "diluted_eps": (
                f"{_EPS_NOTE_TAG}: 希薄化後１株当たり当期利益（円）"
            ),
        },
    )


@dataclass(frozen=True)
class EPSVerificationResult:
    calculated_basic_eps: Decimal
    reported_basic_eps: Decimal
    difference: Decimal
    is_match: bool


def verify_basic_eps(parsed):
    """Recalculate basic EPS and compare it with the reported EDINET value."""

    profit = parsed.parent_profit
    shares = parsed.basic_weighted_average_shares
    reported = parsed.reported_basic_eps

    for label, value in (
        ("親会社帰属利益", profit),
        ("基本加重平均株式数", shares),
        ("公表基本EPS", reported),
    ):
        if not isinstance(value, Decimal) or not value.is_finite():
            raise EdinetParseError(f"{label}が有効な数値ではありません。")

    if profit <= 0:
        raise EdinetParseError("親会社帰属利益が正の値ではありません。")

    if shares <= 0:
        raise EdinetParseError("基本加重平均株式数が正の値ではありません。")

    calculated = profit / shares
    rounded = calculated.quantize(Decimal("0.01"))
    difference = rounded - reported

    return EPSVerificationResult(
        calculated_basic_eps=rounded,
        reported_basic_eps=reported,
        difference=difference,
        is_match=(difference == Decimal("0.00")),
    )
