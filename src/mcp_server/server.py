from mcp.server.fastmcp import FastMCP
from pathlib import Path
from src.mcp_server import analyzer
from src.mcp_server.schemas import ReportSummary
from pydantic import ValidationError
import logging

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
                "账单概览校验失败，字段=%s，类型=%s",
                error["loc"],
                error["type"]
            )
        raise ValueError("Report summary validation failed") from None

if __name__ == "__main__":
    mcp.run(transport="stdio")
