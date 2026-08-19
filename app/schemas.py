from pydantic import BaseModel, Field

class ReconciliationRequest(BaseModel):
    company: str = Field(..., example="Apple Inc.")
    period: str = Field(..., example="FY2024")
    raw_financial_text: str = Field(
        ..., 
        example="Revenue was $391036 million, OpEx was $234560 million, Operating Cash Flow was $118264 million, CapEx was $9471 million."
    )

class ReconciliationResponse(BaseModel):
    company: str
    period: str
    revenue: float
    operating_expenses: float
    operating_income: float
    net_income: float
    operating_cash_flow: float
    capital_expenditures: float
    free_cash_flow: float
    gross_margin_pct: float
    chain_of_thought: str
    verified_math: bool
