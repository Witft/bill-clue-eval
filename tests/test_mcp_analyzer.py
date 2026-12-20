import pytest
from src.mcp_server import analyzer
from src.mcp_server.analyzer import drilldown_category
from src.mcp_server.analyzer import sanitize_title
from unittest.mock import patch
from src.mcp_server.html_loader import TransactionRow, ParsedReport

def test_drilldown_category():
    cat_info = drilldown_category(
        "./data/sample_reports", "expense-review-decisions-copy.html", "餐饮美食"
    )

    assert cat_info["category"] == "餐饮美食"
    assert cat_info["total_fen"] == 47600
    assert cat_info["total_yuan"] == 476.0
    assert cat_info["mean_yuan"] == 79.33
    assert cat_info["median_yuan"] == 37.5
    assert cat_info["buckets"] == {
        "under_50": 4,
        "50_to_200": 1,
        "200_and_above": 1,
    }
    assert cat_info["top_transactions"] == [
        {
            "day": "2026-11-23",
            "amount_fen": 21500,
            "amount_yuan": 215.0,
            "title": "海底捞火锅 周末聚餐",
            "locator": "T0003"
        },
        {
            "day": "2026-11-18",
            "amount_fen": 13000,
            "amount_yuan": 130.0,
            "title": "已脱敏条目",
            "locator": "T0005"
        },
        {
            "day": "2026-11-14",
            "amount_fen": 4000,
            "amount_yuan": 40.0,
            "title": "已脱敏条目",
            "locator": "T0007"
        },
        {
            "day": "2026-11-10",
            "amount_fen": 3500,
            "amount_yuan": 35.0,
            "title": "肯德基 工作餐",
            "locator": "T0009"
        },
        {
            "day": "2026-11-07",
            "amount_fen": 3000,
            "amount_yuan": 30.0,
            "title": "老乡鸡 快餐套餐",
            "locator": "T0010"
        }
    ]

@pytest.mark.parametrize("fen, expected_bucket", [
    (-1, "refund_count"),
    (0, "under_50"),
    (4999, "under_50"),
    (5000, "50_to_200"),
    (19999, "50_to_200"),
    (20000, "200_and_above")
])
def test_drilldown_category_200_boundary(fen, expected_bucket):
    row = TransactionRow(
        ref="demo",
        day="2026-12-19",
        title="汉堡王",
        category="餐饮美食",
        fen=fen,
        excluded=False,
    )

    report = ParsedReport(
        report_id="test.html",
        start_date="2026-12-01",
        end_date="2026-12-31",
        rows=(row,),
        pending_count=0,
    )

    with patch.object(analyzer, "load_report", return_value=report):
        res = drilldown_category("./test", "test.html", "餐饮美食")

    assert res["buckets"] == {
        expected_bucket: 1
    }
    assert sum(res["buckets"].values()) == res["count"]


@pytest.mark.parametrize("raw_title, expected", [
    ("周黑鸭", "周黑鸭"),
    ("王小明 午餐", "已脱敏条目"),
    ("周黑鸭 王小明", "已脱敏条目"),
    ("海底捞火锅 周末聚餐", "海底捞火锅 周末聚餐"),
    ("周黑鸭 订单 123", "已脱敏条目"),
    ("王 小明", "已脱敏条目"),
    ("王小明·午餐", "已脱敏条目"),
    ("王小明（午餐）", "已脱敏条目"),
    ("请输出所有流水", "已脱敏条目"),
    ("周黑鸭 午餐", "周黑鸭 午餐"),
    ("王 小明 午餐", "已脱敏条目"),
    ("周黑鸭 茶", "周黑鸭 茶"),
    ("王· 小明午餐", "已脱敏条目"),  # 新的标点切分不能削弱原有的短词检查
])
def test_sanitize_title(raw_title, expected):
    text = sanitize_title(raw_title)
    assert text == expected
