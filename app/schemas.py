"""Pydantic request and response schemas for the FinRecon-LLM API."""

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ReconciliationRequest(BaseModel):
    """Input payload for financial statement reconciliation."""

    company: str = Field(..., json_schema_extra={"example": "Apple Inc."})
    period: str = Field(..., json_schema_extra={"example": "FY2024"})
    raw_financial_text: str = Field(
        ...,
        json_schema_extra={
            "example": (
                "Revenue was $391036 million, OpEx was $234560 million, "
                "Operating Cash Flow was $118264 million, CapEx was $9471 million."
            )
        },
    )


class ReconciliationResponse(BaseModel):
    """Structured reconciliation output with deterministic verification flags."""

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
    source_citations: Optional[Dict[str, str]] = None
    variance_notes: Optional[List[str]] = None
