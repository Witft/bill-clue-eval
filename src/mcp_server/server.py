from mcp.server.fastmcp import FastMCP
from pathlib import Path
from src.mcp_server import analyzer

mcp = FastMCP("bill-analysis")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "data" / "sample_reports"

@mcp.tool()
def list_reports() -> list[dict]:
    """
    列出已核对的账单报告文件，返回报告ID、账期、支出总额及交易笔数。
    """
    return analyzer.list_reports(REPORT_DIR)

if __name__ == "__main__":
    mcp.run(transport="stdio")