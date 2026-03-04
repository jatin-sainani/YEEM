from pydantic import BaseModel


class CategorySpend(BaseModel):
    category: str
    amount: float


class MonthlyReportResponse(BaseModel):
    month: str
    total_direct: float
    total_others: float
    total_consumption: float
    by_category: list[CategorySpend]

