from pydantic import BaseModel, Field


class CategorySummary(BaseModel):
    category: str
    total_fen: int
    total_yuan: float
    count: int = Field(ge=0)
    ratio: float = Field(allow_inf_nan=False, description="分类金额占总金额的比例，0.25 表示 25%")

class ReportSummary(BaseModel):
    report_id: str
    start_date: str
    end_date: str
    total_fen: int
    total_yuan: float
    included_count: int = Field(ge=0)
    excluded_count: int = Field(ge=0)
    pending_count: int = Field(ge=0)
    categories: list[CategorySummary]
