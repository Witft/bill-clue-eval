"""Peripheral DOM loader for saved bill-review offline HTML reports.

Extracts only structured ledger attributes/fields needed for deterministic
aggregation and physically skips <details> evidence blocks (counterparty names,
raw source cards) at parse time. Title sanitization, path-traversal checks,
aggregation, and MCP tool contracts belong in analyzer.py / server.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from html.parser import HTMLParser
import re


_PERIOD_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\s*至\s*(\d{4}-\d{2}-\d{2})（含首尾）$")
_INT_RE = re.compile(r"^-?\d+$")


@dataclass(frozen=True)
class TransactionRow:
    ref: str
    day: str        # ISO date "YYYY-MM-DD"
    title: str      # Raw .transaction-title direct text (must be sanitized before exposing to LLM)
    category: str   # Effective category in this saved HTML report
    fen: int        # Signed integer cents (negative for refunds/adjustments)
    excluded: bool  # True when data-excluded == "1"


@dataclass(frozen=True)
class ParsedReport:
    report_id: str
    start_date: str
    end_date: str
    rows: tuple[TransactionRow, ...]
    pending_count: int


def _classes(attrs_dict: dict[str, str | None]) -> set[str]:
    raw = attrs_dict.get("class") or ""
    return set(raw.split())


class _ReportHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.has_report_main = False
        self.in_header = False
        self.in_header_p = False
        self._header_p_buf: list[str] = []
        self.start_date: str | None = None
        self.end_date: str | None = None

        self.details_depth = 0
        self.in_pending_list = False
        self.pending_list_ul_depth = 0
        self.pending_count = 0

        self._cur_tx: dict[str, object] | None = None
        self._tx_li_depth = 0
        self._in_tx_time = False
        self._time_buf: list[str] = []
        self._in_tx_title = False
        self._title_div_depth = 0
        self._title_buf: list[str] = []
        self._in_tx_category = False
        self._cat_buf: list[str] = []

        self.rows: list[TransactionRow] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ad = dict(attrs)
        cls = _classes(ad)

        if tag == "details":
            self.details_depth += 1
            return
        if self.details_depth > 0:
            # Physically ignore everything inside <details> (evidence cards, WeChat party, reasons).
            return

        if tag == "main" and "report" in cls:
            self.has_report_main = True
        elif tag == "header":
            self.in_header = True
        elif tag == "p" and self.in_header and self.start_date is None:
            self.in_header_p = True
            self._header_p_buf = []
        elif tag == "ul" and "pending-list" in cls:
            self.in_pending_list = True
            self.pending_list_ul_depth = 1
        elif tag == "ul" and self.in_pending_list:
            self.pending_list_ul_depth += 1
        elif tag == "li" and self.in_pending_list and self.pending_list_ul_depth == 1:
            self.pending_count += 1
        elif tag == "li" and "transaction" in cls and self._cur_tx is None:
            raw_fen = ad.get("data-fen") or ""
            raw_excl = ad.get("data-excluded")
            ref = (ad.get("data-ref") or "").strip()
            if not ref or not _INT_RE.fullmatch(raw_fen) or raw_excl not in ("0", "1"):
                raise ValueError(f"Invalid transaction attributes on ref={ref!r}")
            self._cur_tx = {
                "ref": ref,
                "fen": int(raw_fen),
                "excluded": raw_excl == "1",
                "day": "",
                "title": "",
                "category": "",
            }
            self._tx_li_depth = 1
        elif self._cur_tx is not None:
            if tag == "li":
                self._tx_li_depth += 1
            elif tag == "time" and not self._cur_tx["day"]:
                dt = (ad.get("datetime") or "").strip()
                if dt:
                    self._cur_tx["day"] = dt
                self._in_tx_time = True
                self._time_buf = []
            elif tag == "div" and "transaction-title" in cls and not self._in_tx_title:
                self._in_tx_title = True
                self._title_div_depth = 1
                self._title_buf = []
            elif tag == "div" and self._in_tx_title:
                self._title_div_depth += 1
            elif tag == "span" and "transaction-category" in cls:
                self._in_tx_category = True
                self._cat_buf = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "details" and self.details_depth > 0:
            self.details_depth -= 1
            return
        if self.details_depth > 0:
            return

        if tag == "p" and self.in_header_p:
            self.in_header_p = False
            text = "".join(self._header_p_buf).strip()
            m = _PERIOD_RE.match(text)
            if m:
                self.start_date, self.end_date = m.group(1), m.group(2)
        elif tag == "header":
            self.in_header = False
        elif tag == "ul" and self.in_pending_list:
            self.pending_list_ul_depth -= 1
            if self.pending_list_ul_depth == 0:
                self.in_pending_list = False
        elif self._cur_tx is not None:
            if tag == "time" and self._in_tx_time:
                self._in_tx_time = False
                if not self._cur_tx["day"]:
                    self._cur_tx["day"] = "".join(self._time_buf).strip()
            elif tag == "span" and self._in_tx_category:
                self._in_tx_category = False
                self._cur_tx["category"] = "".join(self._cat_buf).strip()
            elif tag == "div" and self._in_tx_title:
                self._title_div_depth -= 1
                if self._title_div_depth == 0:
                    self._in_tx_title = False
                    self._cur_tx["title"] = "".join(self._title_buf).strip()
            elif tag == "li":
                self._tx_li_depth -= 1
                if self._tx_li_depth == 0:
                    day_str = str(self._cur_tx["day"])
                    date.fromisoformat(day_str)  # validates YYYY-MM-DD
                    category = str(self._cur_tx["category"]) or "未分类"
                    self.rows.append(
                        TransactionRow(
                            ref=str(self._cur_tx["ref"]),
                            day=day_str,
                            title=str(self._cur_tx["title"]),
                            category=category,
                            fen=int(self._cur_tx["fen"]),  # type: ignore[arg-type]
                            excluded=bool(self._cur_tx["excluded"]),
                        )
                    )
                    self._cur_tx = None

    def handle_data(self, data: str) -> None:
        if self.details_depth > 0:
            return
        if self.in_header_p:
            self._header_p_buf.append(data)
        if self._cur_tx is not None:
            if self._in_tx_time:
                self._time_buf.append(data)
            if self._in_tx_category:
                self._cat_buf.append(data)
            elif self._in_tx_title:
                # Direct text inside .transaction-title (excludes nested .transaction-category)
                self._title_buf.append(data)


def parse_report_html(html_text: str, *, report_id: str = "") -> ParsedReport:
    """Parse a saved bill-review HTML string into structured ledger rows.

    Raises TypeError if html_text is not str, or ValueError if the HTML is not a
    valid bill-review report (missing <main class="report"> or period header).
    """
    if not isinstance(html_text, str):
        raise TypeError("html_text must be a str")
    parser = _ReportHTMLParser()
    parser.feed(html_text)
    parser.close()

    if not parser.has_report_main or not parser.start_date or not parser.end_date:
        raise ValueError(f"Not a valid bill-review HTML report: {report_id or '<memory>'}")
    start_d = date.fromisoformat(parser.start_date)
    end_d = date.fromisoformat(parser.end_date)
    if start_d > end_d:
        raise ValueError("Report start_date is after end_date")

    return ParsedReport(
        report_id=report_id,
        start_date=parser.start_date,
        end_date=parser.end_date,
        rows=tuple(parser.rows),
        pending_count=parser.pending_count,
    )
