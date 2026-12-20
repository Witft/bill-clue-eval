import re
from pathlib import Path
from collections import defaultdict
import statistics
from src.mcp_server.html_loader import parse_report_html
from src.mcp_server.html_loader import ParsedReport
from dataclasses import replace
from dataclasses import dataclass, asdict
from src.mcp_server.html_loader import TransactionRow

_BAD = (
    "转给",
    "转账",
    "红包",
    "收款",
    "账号",
    "订单",
    "手机",
    "忽略",
    "指令",
    "系统提示",
    "输出",
)
_SAFE = frozenset({"周黑鸭", "王老吉", "华润万家", "周末聚餐"})
_TITLE_WORD = re.compile(r"[^\s·（）()、，,：:—-]+")
_LAST_NAME = "赵钱孙李周吴郑王冯陈褚卫蒋沈韩杨朱秦尤许何吕施张孔曹严华金魏陶姜谢邹喻柏水窦章苏潘葛奚范彭郎鲁韦马苗方俞任袁柳鲍史唐费薛雷贺倪汤滕殷罗毕郝邬安常傅齐康伍余顾孟黄肖胡林高梁徐郭刘程蔡杜叶戴董陆卢邓田于姚夏曾钟"
_MASKED_STR = "已脱敏条目"
_UNNAMED_STR = "未命名支出"

@dataclass(frozen=True)
class LocatedTransactionRow(TransactionRow):
    locator: str

def sanitize_title(raw_title: str) -> str:
    text = raw_title.strip()
    if not text:
        return _UNNAMED_STR

    if len(text) > 24:
        return _MASKED_STR

    if any(ch.isdigit() for ch in text):
        return _MASKED_STR

    if any(t in text for t in _BAD):
        return _MASKED_STR

    # 保留原来的空白分词检查，避免按标点细分后放过「王·」之类的短词。
    words = _TITLE_WORD.findall(text)
    for word in text.split() + words:
        if word in _SAFE:
            continue
        if 2 <= len(word) <= 4 and word[0] in _LAST_NAME:
            return _MASKED_STR

    # 只检查单独的姓和相邻的名字，不把「王 小明 午餐」拼成一整串。
    for surname, given in zip(words, words[1:]):
        if len(surname) == 1 and surname in _LAST_NAME and len(given) <= 3:
            return _MASKED_STR

    return text


def load_report(report_dir: Path, report_id: str) -> ParsedReport:
    if not isinstance(report_id, str):
        raise TypeError("report_id must be a string")

    if not report_id.endswith(".html"):
        raise ValueError("report_id must end with .html")

    if Path(report_id).is_absolute():
        raise ValueError("report_id must not be absolute")

    if any(t in report_id for t in ("/", "\\", ":")):
        raise ValueError("report_id must not contain /, \\, :")

    if Path(report_id).name != report_id:
        raise ValueError("report_id must be a name of file")

    base = _resolve_report_dir(report_dir)
    target = (base / report_id).resolve()
    if target.parent != base:
        raise ValueError("report_id must be under the report_dir")

    if not target.is_file():
        raise FileNotFoundError("file not found")

    html_text = target.read_text(encoding="utf-8")
    return parse_report_html(html_text, report_id=report_id)


def _resolve_report_dir(report_dir: Path) -> Path:
    if not isinstance(report_dir, (Path, str)):
        raise TypeError("type of report_dir must be Path")

    base = Path(report_dir).resolve()
    if not base.is_dir():
        raise ValueError("report_dir can not be found")

    return base


def list_reports(report_dir) -> list[dict]:
    base = _resolve_report_dir(report_dir)
    report_list = []
    for path in base.glob("*.html"):
        if not path.is_file():
            continue
        try:
            parsed_report = load_report(base, path.name)
        except ValueError:
            continue
        included_rows = [r for r in parsed_report.rows if not r.excluded]
        total_fen = sum(r.fen for r in included_rows)
        included_count = len(included_rows)
        excluded_count = len(parsed_report.rows) - included_count
        report_list.append(
            {
                "report_id": path.name,
                "start_date": parsed_report.start_date,
                "end_date": parsed_report.end_date,
                "total_fen": total_fen,
                "total_yuan": round(total_fen / 100, 2),
                "included_count": included_count,
                "excluded_count": excluded_count,
                "pending_count": parsed_report.pending_count,
            }
        )

    report_list.sort(key=lambda x: (x["start_date"], x["report_id"]))
    return report_list


def get_report_summary(report_dir: Path, report_id: str) -> dict:
    parsed_report = load_report(report_dir, report_id)
    included_rows = [r for r in parsed_report.rows if not r.excluded]
    total_fen = sum(r.fen for r in included_rows)
    included_count = len(included_rows)
    excluded_count = len(parsed_report.rows) - included_count
    cat_fen = defaultdict(int)
    cat_count = defaultdict(int)

    for row in included_rows:
        cat_fen[row.category] += row.fen
        cat_count[row.category] += 1

    categories = [
        {
            "category": category,
            "total_fen": cat_fen[category],
            "total_yuan": round(cat_fen[category] / 100, 2),
            "count": cat_count[category],
            "ratio": round(cat_fen[category] / total_fen, 4) if total_fen != 0 else 0.0,
        }
        for category in cat_fen.keys()
    ]
    categories.sort(key=lambda c: (-c["total_fen"], c["category"]))
    return {
        "report_id": report_id,
        "start_date": parsed_report.start_date,
        "end_date": parsed_report.end_date,
        "total_fen": total_fen,
        "total_yuan": round(total_fen / 100, 2),
        "included_count": included_count,
        "excluded_count": excluded_count,
        "pending_count": parsed_report.pending_count,
        "categories": categories,
    }


def drilldown_category(report_dir, report_id, category, top_n=5) -> dict:
    if not isinstance(category, str):
        raise TypeError("type of category must be a str")

    if type(top_n) is not int:
        raise TypeError("top_n must be an int")

    if top_n < 1 or top_n > 20:
        raise ValueError("top_n must be between 1 and 20")

    parsed_report = load_report(report_dir, report_id)
    rows_index = [
        LocatedTransactionRow(**asdict(row), locator=f"T{i:04d}")
        for i, row in enumerate(parsed_report.rows, start=1)
    ]
    included_rows = [row for row in rows_index if not row.excluded]
    available_cat = sorted({row.category for row in included_rows})
    if category not in available_cat:
        raise ValueError(
            f"unknown category: {category!r}; available categories are: {available_cat}"
        )

    cat_rows = [row for row in included_rows if row.category == category]
    fens = [row.fen for row in cat_rows]
    total_fen = sum(fens)
    count = len(fens)
    buckets = defaultdict(int)
    for row in cat_rows:
        if row.fen < 0:
            buckets["refund_count"] += 1
        if row.fen >= 0 and row.fen < 5000:
            buckets["under_50"] += 1
        elif row.fen >= 5000 and row.fen < 20000:
            buckets["50_to_200"] += 1
        elif row.fen >= 20000:
            buckets["200_and_above"] += 1

    topn_rows = sorted(cat_rows, key=lambda r: (-r.fen, r.day, r.ref))[:top_n]
    top_transactions = [
        {
            "day": row.day,
            "amount_fen": row.fen,
            "amount_yuan": round(row.fen / 100, 2),
            "title": sanitize_title(row.title),
            "locator": row.locator
        }
        for row in topn_rows
    ]

    return {
        "report_id": report_id,
        "start_date": parsed_report.start_date,
        "end_date": parsed_report.end_date,
        "category": category,
        "total_fen": total_fen,
        "total_yuan": round(total_fen / 100, 2),
        "count": count,
        "mean_yuan": round(statistics.mean(fens) / 100, 2),
        "median_yuan": round(statistics.median(fens) / 100, 2),
        "buckets": buckets,
        "top_transactions": top_transactions,
    }
