from mcp.server.fastmcp import FastMCP
from pathlib import Path
from src.mcp_server import analyzer
from src.mcp_server.schemas import ReportSummary
from pydantic import ValidationError, Field
import logging
from typing import Annotated, Any

mcp = FastMCP("bill-analysis")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "data" / "sample_reports"
logger = logging.getLogger(__name__)

@mcp.tool()
def list_reports() -> list[dict]:
    """
    列出已核对的账单报告文件，返回报告ID、账期、支出总额及交易笔数。
    """
    return analyzer.list_reports(REPORT_DIR)


@mcp.tool()
def get_report_summary(report_id: str) -> ReportSummary:
    """获取某个账单报告文件的概览

    Args:
        report_id (str): 账单文件名，可从list_reports工具的返回中的report_id字段获取到

    Returns:
        ReportSummary: 账单报告概览，包含以下字段：
        - report_id: 报告文件名
        - start_date, end_date: 账期起止日期
        - total_fen, total_yuan: 计入统计的支出总额，分别以分和元为单位
        - included_count: 计入统计的交易笔数
        - excluded_count: 已排除的交易笔数
        - pending_count: 待确认条目数
        - categories: 按支出金额降序排列的分类汇总列表，
          每项包含 category（分类名称）、total_fen、total_yuan、
          count（交易笔数）、ratio（分类金额占总金额的比例）
    """
    summary = analyzer.get_report_summary(REPORT_DIR, report_id)
    try:
        return ReportSummary.model_validate(summary)
    except ValidationError as e:
        logger.error("tool=get_report_summary")
        for error in e.errors(include_input=False):
            logger.error(
                "账单概览校验失败，字段=%s，类型=%s", error["loc"], error["type"]
            )
        raise ValueError("Report summary validation failed") from None


@mcp.tool()
def drilldown_category(
    report_id: str,
    category: str,
    top_n: Annotated[int, Field(strict=True, ge=1, le=20)] = 5
) -> dict[str, Any]:
    """
        查询指定账单报告中某个分类的详细统计信息及金额
    最高的前 N 笔脱敏交易明细。

    当需要分析某个分类的消费金额分布、平均金额、
    中位数或大额交易明细时使用。

    如果仅需要分类的累计金额、交易笔数或金额占比，
    使用 get_report_summary 即可，无需调用本工具。

    参数：
    - report_id：从 list_reports 返回结果中的
      report_id 字段获取。
    - category：必须使用同一份报告的 get_report_summary
      返回结果中 categories[].category 的原始值，
      不得自行构造、缩写或使用近义词替代。
    - top_n：返回的交易明细数量上限，取值为 1～20
      的整数，默认 5。当用户明确指定想查询金额最高的前n笔时，此参数传n，否则使用默认值。

    返回：
    - 该分类所有已纳入统计交易的总金额、笔数、
      平均金额、中位数及金额分档统计。
    - 按金额降序排列的前 N 笔脱敏交易明细。

    注意：
    top_n 仅限制返回的明细数量，不影响统计范围。

    """
    return analyzer.drilldown_category(REPORT_DIR, report_id, category, top_n)

if __name__ == "__main__":
    mcp.run(transport="stdio")
