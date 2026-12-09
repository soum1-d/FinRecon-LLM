"""API, mutation, provenance, and offline handling tests for app/main.py."""

import json
from unittest.mock import MagicMock, patch

import requests
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE_REQUEST = {
    "company": "Apple Inc.",
    "period": "FY2024",
    "raw_financial_text": (
        "Revenue was $391,036 million, OpEx was $234,560 million, "
        "Operating Cash Flow was $118,264 million, CapEx was $9,471 million."
    ),
}


def _mock_ollama_response(data: dict) -> MagicMock:
    """Builds a mocked HTTP 200 requests.Response returning fenced JSON."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "response": (
            "Step 1: Operating Income = 391036 - 234560 = 156476.\n"
            "Step 2: FCF = 118264 - 9471 = 108793.\n\n"
            f"```json\n{json.dumps(data, indent=2)}\n```"
        )
    }
    return mock_resp


def test_health_endpoint():
    """Verify GET / returns online status and model name."""
    res = client.get("/")
    assert res.status_code == 200
    assert res.json() == {"status": "online", "model": "financial-analyst"}


def test_reconcile_valid_returns_verified_math_and_citations():
    """Verify valid LLM output returns verified_math=True and provenance citations."""
    valid_data = {
        "company": "Apple Inc.",
        "period": "FY2024",
        "revenue": 391036.0,
        "operating_expenses": 234560.0,
        "operating_income": 156476.0,
        "net_income": 128310.32,
        "operating_cash_flow": 118264.0,
        "capital_expenditures": 9471.0,
        "free_cash_flow": 108793.0,
        "gross_margin_pct": 70.0,
    }
    with patch("app.main.requests.post", return_value=_mock_ollama_response(valid_data)):
        res = client.post("/v1/reconcile", json=SAMPLE_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["verified_math"] is True
    assert body["free_cash_flow"] == 108793.0
    assert body["source_citations"] is not None
    assert "revenue" in body["source_citations"]
    assert "operating_cash_flow" in body["source_citations"]
    assert body["variance_notes"] == []


def test_reconcile_flags_arithmetic_discrepancy():
    """Verify arithmetic error returns verified_math=False with variance_notes."""
    bad_math = {
        "company": "Apple Inc.",
        "period": "FY2024",
        "revenue": 391036.0,
        "operating_expenses": 234560.0,
        "operating_income": 156476.0,
        "net_income": 128310.32,
        "operating_cash_flow": 118264.0,
        "capital_expenditures": 9471.0,
        "free_cash_flow": 109802.0,  # Off by $1009 from 108793.0
        "gross_margin_pct": 70.0,
    }
    with patch("app.main.requests.post", return_value=_mock_ollama_response(bad_math)):
        res = client.post("/v1/reconcile", json=SAMPLE_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["verified_math"] is False
    assert body["variance_notes"]


def test_reconcile_mutation_nudge_capex_and_ocf_by_one_dollar():
    """Mutation test: nudging CapEx or OCF by $1.00 trips the $0.01 math gate."""
    base = {
        "company": "Apple Inc.",
        "period": "FY2024",
        "revenue": 391036.0,
        "operating_expenses": 234560.0,
        "operating_income": 156476.0,
        "net_income": 128310.32,
        "operating_cash_flow": 118264.0,
        "capital_expenditures": 9471.0,
        "free_cash_flow": 108793.0,
        "gross_margin_pct": 70.0,
    }
    # Nudge CapEx by +$1.00 without updating FCF
    mutated_capex = {**base, "capital_expenditures": 9472.0}
    with patch("app.main.requests.post", return_value=_mock_ollama_response(mutated_capex)):
        res_capex = client.post("/v1/reconcile", json=SAMPLE_REQUEST)
    assert res_capex.status_code == 200
    assert res_capex.json()["verified_math"] is False

    # Nudge OCF by +$1.00 without updating FCF
    mutated_ocf = {**base, "operating_cash_flow": 118265.0}
    with patch("app.main.requests.post", return_value=_mock_ollama_response(mutated_ocf)):
        res_ocf = client.post("/v1/reconcile", json=SAMPLE_REQUEST)
    assert res_ocf.status_code == 200
    assert res_ocf.json()["verified_math"] is False


def test_reconcile_catches_right_math_wrong_row_provenance_mismatch():
    """Verify internally consistent math with numbers absent from raw text fails provenance."""
    ungrounded = {
        "company": "Apple Inc.",
        "period": "FY2024",
        "revenue": 500000.0,
        "operating_expenses": 300000.0,
        "operating_income": 200000.0,  # 500k - 300k is mathematically valid
        "net_income": 164000.0,
        "operating_cash_flow": 200000.0,
        "capital_expenditures": 50000.0,
        "free_cash_flow": 150000.0,  # 200k - 50k is mathematically valid, but wrong row
        "gross_margin_pct": 64.0,
    }
    with patch("app.main.requests.post", return_value=_mock_ollama_response(ungrounded)):
        res = client.post("/v1/reconcile", json=SAMPLE_REQUEST)

    assert res.status_code == 200
    body = res.json()
    assert body["verified_math"] is False
    assert any("Provenance" in note for note in (body["variance_notes"] or []))


def test_reconcile_returns_503_when_ollama_offline():
    """Verify connection failure to Ollama returns HTTP 503 instead of silent fallback."""
    with patch(
        "app.main.requests.post",
        side_effect=requests.exceptions.ConnectionError("Connection refused"),
    ):
        res = client.post("/v1/reconcile", json=SAMPLE_REQUEST)

    assert res.status_code == 503
    assert "Ollama" in res.json()["detail"]


def test_reconcile_returns_503_when_ollama_returns_non_200():
    """Verify non-200 response from Ollama returns HTTP 503."""
    mock_resp = MagicMock()
    mock_resp.status_code = 500
    mock_resp.text = "internal error"
    with patch("app.main.requests.post", return_value=mock_resp):
        res = client.post("/v1/reconcile", json=SAMPLE_REQUEST)

    assert res.status_code == 503


def test_reconcile_returns_502_on_unparseable_llm_output():
    """Verify malformed LLM text returns HTTP 502 instead of fake fallback numbers."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"response": "Sorry, I cannot output JSON right now."}
    with patch("app.main.requests.post", return_value=mock_resp):
        res = client.post("/v1/reconcile", json=SAMPLE_REQUEST)

    assert res.status_code == 502
    assert "Invalid JSON" in res.json()["detail"]


def test_reconcile_returns_502_when_ollama_envelope_not_json():
    """Verify non-JSON HTTP 200 envelope from Ollama returns HTTP 502 instead of 500."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.side_effect = ValueError("Expecting value: line 1 column 1")
    with patch("app.main.requests.post", return_value=mock_resp):
        res = client.post("/v1/reconcile", json=SAMPLE_REQUEST)

    assert res.status_code == 502
    assert "Invalid JSON envelope" in res.json()["detail"]
