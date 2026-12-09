"""Unit and live-mode tests for src/evaluate.py metric calculation."""

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.evaluate import check_faithfulness, evaluate_responses, run_benchmark


def _make_assistant_json(overrides=None) -> str:
    """Build a fenced JSON assistant response with valid defaults."""
    payload = {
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
    if overrides:
        payload.update(overrides)
    return f"Step 1: Verify math.\n\n```json\n{json.dumps(payload, indent=2)}\n```"


SAMPLE_PROMPT = (
    "Perform financial statement reconciliation and Free Cash Flow analysis for Apple Inc. (FY2024). "
    "Raw figures: Revenue: $391036.0M, OpEx: $234560.0M, OCF: $118264.0M, CapEx: $9471.0M."
)


def test_evaluate_responses_all_pass():
    """Verify 100% schema, math, and multi-field faithfulness on valid output."""
    metrics = evaluate_responses([(SAMPLE_PROMPT, _make_assistant_json())])
    assert metrics["total"] == 1
    assert metrics["json_schema_pass_rate"] == 100.0
    assert metrics["numerical_accuracy"] == 100.0
    assert metrics["faithfulness_score"] == 100.0


def test_evaluate_responses_rejects_missing_schema_field():
    """Verify missing required field fails JSON schema pass rate."""
    incomplete = json.dumps({"company": "Apple Inc.", "revenue": 391036.0})
    metrics = evaluate_responses([(SAMPLE_PROMPT, f"```json\n{incomplete}\n```")])
    assert metrics["json_schema_pass_rate"] == 0.0
    assert metrics["numerical_accuracy"] == 0.0


def test_evaluate_responses_catches_math_error_even_if_schema_valid():
    """Verify arithmetic error lowers numerical_accuracy while keeping schema pass."""
    bad_math = _make_assistant_json({"free_cash_flow": 109802.0})
    metrics = evaluate_responses([(SAMPLE_PROMPT, bad_math)])
    assert metrics["json_schema_pass_rate"] == 100.0
    assert metrics["numerical_accuracy"] == 0.0
    assert metrics["faithfulness_score"] == 100.0


def test_faithfulness_checks_all_four_primary_inputs():
    """Verify multi-field faithfulness fails when OpEx/OCF/CapEx are ungrounded."""
    data = json.loads(_make_assistant_json().split("```json")[1].split("```")[0])
    assert check_faithfulness(data, SAMPLE_PROMPT) is True

    # Revenue matches prompt, but CapEx was hallucinated
    hallucinated_capex = {**data, "capital_expenditures": 99999.0}
    assert check_faithfulness(hallucinated_capex, SAMPLE_PROMPT) is False

    # Comma-formatted prompt numbers still match
    comma_prompt = (
        "Revenue: $391,036M, OpEx: $234,560M, OCF: $118,264M, CapEx: $9,471M."
    )
    assert check_faithfulness(data, comma_prompt) is True


def test_run_benchmark_live_queries_ollama_with_limit(tmp_path: Path):
    """Verify live benchmark queries Ollama for --limit samples and returns metrics."""
    valid_file = tmp_path / "valid.jsonl"
    row = {
        "messages": [
            {"role": "system", "content": "You are a financial analyst."},
            {"role": "user", "content": SAMPLE_PROMPT},
            {"role": "assistant", "content": _make_assistant_json()},
        ]
    }
    valid_file.write_text(
        "\n".join(json.dumps(row) for _ in range(5)) + "\n", encoding="utf-8"
    )

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"response": _make_assistant_json()}

    with patch("src.evaluate.requests.post", return_value=mock_resp) as mock_post:
        metrics = run_benchmark(live=True, limit=2, valid_file=valid_file)

    assert mock_post.call_count == 2
    assert mock_post.call_args.kwargs["json"]["model"] == "financial-analyst"
    assert metrics["total"] == 2
    assert metrics["json_schema_pass_rate"] == 100.0
    assert metrics["numerical_accuracy"] == 100.0
    assert metrics["faithfulness_score"] == 100.0
