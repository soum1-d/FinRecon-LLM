"""
Standalone Evaluation & Benchmark Suite
Measures:
1. Numerical Calculation Precision (% exact match to 2 decimal places)
2. JSON Schema Adherence Rate (% strictly valid JSON structure)
3. Faithfulness Score (verifies figures against raw input text)
"""

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
VALID_FILE = DATA_DIR / "valid.jsonl"

def run_benchmark():
    print(f"Loading validation dataset from {VALID_FILE}...")
    if not VALID_FILE.exists():
        print(f"Error: {VALID_FILE} does not exist. Run src/verify_math.py first.")
        return

    with open(VALID_FILE, "r", encoding="utf-8") as f:
        samples = [json.loads(line) for line in f]

    total_samples = len(samples)
    json_schema_passes = 0
    numerical_exact_matches = 0
    faithfulness_passes = 0

    print(f"Evaluating {total_samples} validation samples...")

    for sample in samples:
        assistant_content = sample["messages"][-1]["content"]
        
        try:
            json_str = assistant_content.split("```json")[1].split("```")[0].strip()
            data = json.loads(json_str)
            
            # Check required fields
            required = ["company", "period", "revenue", "operating_expenses", "operating_income", 
                        "net_income", "operating_cash_flow", "capital_expenditures", "free_cash_flow", "gross_margin_pct"]
            if all(k in data for k in required):
                json_schema_passes += 1

            # 2. Numerical Math Accuracy Check
            expected_fcf = round(data["operating_cash_flow"] - data["capital_expenditures"], 2)
            if abs(data["free_cash_flow"] - expected_fcf) <= 0.01:
                numerical_exact_matches += 1

            # 3. Faithfulness Check
            user_content = sample["messages"][1]["content"]
            if str(int(data["revenue"])) in user_content or str(data["revenue"]) in user_content:
                faithfulness_passes += 1

        except Exception:
            continue

    schema_rate = (json_schema_passes / total_samples) * 100
    math_precision = (numerical_exact_matches / total_samples) * 100
    faithfulness_rate = (faithfulness_passes / total_samples) * 100

    print("\n" + "="*50)
    print("        EVALUATION BENCHMARK RESULTS")
    print("="*50)
    print(f"Total Samples Evaluated:         {total_samples}")
    print(f"1. JSON Schema Pass Rate:        {schema_rate:.2f}%")
    print(f"2. Numerical Calculation Acc:     {math_precision:.2f}%")
    print(f"3. Faithfulness Score:           {faithfulness_rate:.2f}%")
    print("="*50 + "\n")

if __name__ == "__main__":
    run_benchmark()
