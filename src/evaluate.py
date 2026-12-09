"""Standalone Evaluation & Live Benchmark Suite for FinRecon-LLM.

Measures:
1. JSON Schema Adherence Rate (% strictly valid JSON with all required fields)
2. Numerical Calculation Accuracy (% passing verify_math_expression <= $0.01)
3. Multi-Field Faithfulness Score (verifies revenue, opex, ocf, and capex against prompt)
"""

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import requests

from src.verify_math import verify_math_expression

DATA_DIR = Path(__file__).parent.parent / "data"
VALID_FILE = DATA_DIR / "valid.jsonl"
DEFAULT_OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL_NAME = "financial-analyst"

REQUIRED_FIELDS = (
    "company",
    "period",
    "revenue",
    "operating_expenses",
    "operating_income",
    "net_income",
    "operating_cash_flow",
    "capital_expenditures",
    "free_cash_flow",
    "gross_margin_pct",
)
_FAITHFULNESS_FIELDS = (
    "revenue",
    "operating_expenses",
    "operating_cash_flow",
    "capital_expenditures",
)
_NUMBER_PATTERN = re.compile(r"\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)")


def extract_json_payload(text: str) -> dict:
    """Extract and parse a JSON object from fenced or raw model output."""
    if "```json" in text:
        json_str = text.split("```json", 1)[1].split("```", 1)[0].strip()
    elif "```" in text:
        json_str = text.split("```", 1)[1].split("```", 1)[0].strip()
    else:
        json_str = text.strip()
    parsed = json.loads(json_str)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object")
    return parsed


def _extract_numeric_tokens(text: str) -> List[float]:
    """Parse all dollar/numeric literals from source prompt text."""
    values: List[float] = []
    for match in _NUMBER_PATTERN.finditer(text):
        try:
            values.append(float(match.group(1).replace(",", "")))
        except ValueError:
            continue
    return values


def check_faithfulness(data: dict, user_prompt: str) -> bool:
    """Verify revenue, opex, ocf, and capex appear in user_prompt within $0.01."""
    prompt_numbers = _extract_numeric_tokens(user_prompt)
    if not prompt_numbers:
        return False

    for field in _FAITHFULNESS_FIELDS:
        if field not in data:
            return False
        try:
            target = float(data[field])
        except (TypeError, ValueError):
            return False
        if not any(abs(candidate - target) <= 0.01 for candidate in prompt_numbers):
            return False
    return True


def evaluate_responses(pairs: Sequence[Tuple[str, str]]) -> Dict[str, float]:
    """Compute schema pass rate, math accuracy, and faithfulness across (prompt, output) pairs."""
    total = len(pairs)
    if total == 0:
        return {
            "total": 0,
            "json_schema_pass_rate": 0.0,
            "numerical_accuracy": 0.0,
            "faithfulness_score": 0.0,
        }

    schema_passes = 0
    math_passes = 0
    faithfulness_passes = 0

    for user_prompt, assistant_text in pairs:
        try:
            data = extract_json_payload(assistant_text)
        except (ValueError, TypeError, json.JSONDecodeError):
            continue

        if all(key in data for key in REQUIRED_FIELDS):
            schema_passes += 1

        try:
            math_ok, _ = verify_math_expression(
                rev=float(data["revenue"]),
                opex=float(data["operating_expenses"]),
                opinc=float(data["operating_income"]),
                net_inc=float(data["net_income"]),
                ocf=float(data["operating_cash_flow"]),
                capex=float(data["capital_expenditures"]),
                fcf=float(data["free_cash_flow"]),
            )
            if math_ok:
                math_passes += 1
        except (KeyError, TypeError, ValueError):
            pass

        if check_faithfulness(data, user_prompt):
            faithfulness_passes += 1

    return {
        "total": total,
        "json_schema_pass_rate": round((schema_passes / total) * 100.0, 2),
        "numerical_accuracy": round((math_passes / total) * 100.0, 2),
        "faithfulness_score": round((faithfulness_passes / total) * 100.0, 2),
    }


def query_ollama(
    system_prompt: str,
    user_prompt: str,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_MODEL_NAME,
    timeout: int = 120,
) -> str:
    """Send a single non-streaming generation request to the local Ollama server."""
    payload = {
        "model": model,
        "prompt": f"{system_prompt}\n\n{user_prompt}",
        "stream": False,
    }
    response = requests.post(ollama_url, json=payload, timeout=timeout)
    if response.status_code != 200:
        raise RuntimeError(f"Ollama returned HTTP {response.status_code}: {response.text}")
    return response.json().get("response", "")


def run_benchmark(
    live: bool = False,
    limit: Optional[int] = None,
    valid_file: Path = VALID_FILE,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_MODEL_NAME,
) -> Dict[str, float]:
    """Run static validation evaluation or live Ollama benchmarking."""
    print(f"Loading validation dataset from {valid_file}...")
    if not valid_file.exists():
        raise FileNotFoundError(
            f"{valid_file} does not exist. Run src/verify_math.py first."
        )

    with open(valid_file, "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f if line.strip()]

    if limit is not None:
        samples = samples[:limit]

    mode_label = f"LIVE Ollama ({model})" if live else "STATIC validation dataset"
    print(f"Evaluating {len(samples)} samples in {mode_label} mode...")

    pairs: List[Tuple[str, str]] = []
    for idx, sample in enumerate(samples, start=1):
        messages = sample["messages"]
        system_prompt = messages[0]["content"]
        user_prompt = messages[1]["content"]
        if live:
            print(f"  [{idx}/{len(samples)}] Querying {model}...")
            output_text = query_ollama(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                ollama_url=ollama_url,
                model=model,
            )
        else:
            output_text = messages[-1]["content"]
        pairs.append((user_prompt, output_text))

    metrics = evaluate_responses(pairs)

    print("\n" + "=" * 52)
    print(f"        EVALUATION BENCHMARK RESULTS ({'LIVE' if live else 'STATIC'})")
    print("=" * 52)
    print(f"Total Samples Evaluated:         {metrics['total']}")
    print(f"1. JSON Schema Pass Rate:        {metrics['json_schema_pass_rate']:.2f}%")
    print(f"2. Numerical Calculation Acc:    {metrics['numerical_accuracy']:.2f}%")
    print(f"3. Faithfulness Score:           {metrics['faithfulness_score']:.2f}%")
    print("=" * 52 + "\n")
    return metrics


def main() -> None:
    """CLI entrypoint for static or live Ollama evaluation."""
    parser = argparse.ArgumentParser(description="Evaluate FinRecon-LLM outputs.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Query local Ollama http://localhost:11434/api/generate instead of static responses.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Number of validation samples to evaluate (defaults to 10 when --live, all otherwise).",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL_NAME)
    parser.add_argument("--url", default=DEFAULT_OLLAMA_URL)
    args = parser.parse_args()

    effective_limit = args.limit if args.limit is not None else (10 if args.live else None)
    run_benchmark(
        live=args.live,
        limit=effective_limit,
        ollama_url=args.url,
        model=args.model,
    )


if __name__ == "__main__":
    main()
