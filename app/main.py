"""FastAPI Microservice for Production LLM Financial Reconciliation.

Exposes POST /v1/reconcile with strict Pydantic validation, provenance
grounding, and deterministic math verification guardrails backed by the local
Ollama ``financial-analyst`` model.
"""

import json
import re
from typing import Dict, List, Optional, Tuple

import requests
from fastapi import FastAPI, HTTPException

from app.schemas import ReconciliationRequest, ReconciliationResponse
from src.verify_math import verify_math_expression

app = FastAPI(
    title="Enterprise Financial Analyst LLM API",
    description="Production API with zero-hallucination math validation guardrails",
    version="1.0.0",
)

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "financial-analyst"
_NUMBER_PATTERN = re.compile(r"\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)")
_PROVENANCE_FIELDS = (
    "revenue",
    "operating_expenses",
    "operating_cash_flow",
    "capital_expenditures",
)


@app.get("/")
def read_root() -> Dict[str, str]:
    """Return service health and active Ollama model name."""
    return {"status": "online", "model": MODEL_NAME}


@app.post("/v1/reconcile", response_model=ReconciliationResponse)
def reconcile_financials(req: ReconciliationRequest) -> ReconciliationResponse:
    """Reconcile raw financial text via Ollama and enforce deterministic guardrails."""
    system_prompt = (
        "You are an enterprise financial analyst assistant. Output step-by-step "
        "chain-of-thought financial reconciliation and output structured JSON."
    )
    user_prompt = (
        f"Perform financial reconciliation for {req.company} ({req.period}). "
        f"Raw text:\n{req.raw_financial_text}"
    )

    payload = {
        "model": MODEL_NAME,
        "prompt": f"{system_prompt}\n\n{user_prompt}",
        "stream": False,
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=30)
    except requests.exceptions.RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Ollama inference service unavailable: {exc}",
        ) from exc

    if response.status_code != 200:
        raise HTTPException(
            status_code=503,
            detail=f"Ollama returned HTTP {response.status_code}",
        )

    try:
        envelope = response.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Invalid JSON envelope from Ollama: {exc}",
        ) from exc

    if not isinstance(envelope, dict):
        raise HTTPException(
            status_code=502,
            detail="Invalid JSON envelope from Ollama: expected JSON object",
        )

    result_text = envelope.get("response", "")
    return parse_and_validate_llm_response(req, result_text)


def _extract_json_block(llm_text: str) -> dict:
    """Extract and parse a JSON object from fenced or raw LLM text."""
    if "```json" in llm_text:
        json_str = llm_text.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in llm_text:
        json_str = llm_text.split("```", 1)[1].split("```", 1)[0].strip()
    else:
        json_str = llm_text.strip()
    return json.loads(json_str)


def _find_source_span(
    value: float, raw_text: str, period: str
) -> Optional[str]:
    """Find a numeric match in raw_text within $0.01 tolerance and return snippet."""
    for match in _NUMBER_PATTERN.finditer(raw_text):
        try:
            candidate = float(match.group(1).replace(",", ""))
        except ValueError:
            continue
        if abs(candidate - value) <= 0.01:
            start = max(0, match.start() - 16)
            end = min(len(raw_text), match.end() + 16)
            snippet = raw_text[start:end].strip()
            return f"{period}: '{snippet}'"
    return None


def _verify_provenance(
    data: dict, req: ReconciliationRequest
) -> Tuple[bool, Dict[str, str], List[str]]:
    """Verify extracted primary figures exist in raw_financial_text."""
    citations: Dict[str, str] = {}
    notes: List[str] = []
    all_grounded = True

    for field in _PROVENANCE_FIELDS:
        val = float(data.get(field, 0.0))
        span = _find_source_span(val, req.raw_financial_text, req.period)
        if span is not None:
            citations[field] = span
        else:
            all_grounded = False
            notes.append(
                f"Provenance mismatch: {field}={val} not found in raw_financial_text"
            )

    return all_grounded, citations, notes


def parse_and_validate_llm_response(
    req: ReconciliationRequest, llm_text: str
) -> ReconciliationResponse:
    """Parse LLM output and enforce deterministic math and provenance guardrails."""
    try:
        data = _extract_json_block(llm_text)
        rev = float(data.get("revenue", 0.0))
        opex = float(data.get("operating_expenses", 0.0))
        opinc = float(data.get("operating_income", 0.0))
        net_inc = float(data.get("net_income", 0.0))
        ocf = float(data.get("operating_cash_flow", 0.0))
        capex = float(data.get("capital_expenditures", 0.0))
        fcf = float(data.get("free_cash_flow", 0.0))
        gm_pct = float(data.get("gross_margin_pct", 0.0))
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Invalid JSON payload from Ollama model: {exc}",
        ) from exc

    math_ok, math_reason = verify_math_expression(
        rev=rev,
        opex=opex,
        opinc=opinc,
        net_inc=net_inc,
        ocf=ocf,
        capex=capex,
        fcf=fcf,
    )
    provenance_ok, citations, variance_notes = _verify_provenance(data, req)
    if not math_ok:
        variance_notes.insert(0, math_reason)

    return ReconciliationResponse(
        company=str(data.get("company", req.company)),
        period=str(data.get("period", req.period)),
        revenue=rev,
        operating_expenses=opex,
        operating_income=opinc,
        net_income=net_inc,
        operating_cash_flow=ocf,
        capital_expenditures=capex,
        free_cash_flow=fcf,
        gross_margin_pct=gm_pct,
        chain_of_thought=llm_text,
        verified_math=bool(math_ok and provenance_ok),
        source_citations=citations,
        variance_notes=variance_notes,
    )
