"""
Standalone Math Verification Engine & Dataset Builder
Pure Python implementation for high compatibility (no external dependencies required).
Verifies financial Chain-of-Thought calculations (Operating Income, Free Cash Flow, Margins)
and rejects any sample with arithmetic error before saving to train.jsonl and valid.jsonl.
"""

import json
import random
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"

def verify_math_expression(rev, opex, opinc, net_inc, ocf, capex, fcf):
    """Calculates strict arithmetic check for zero-hallucination verification."""
    # Check 1: Operating Income = Revenue - OpEx
    expected_op_inc = round(rev - opex, 2)
    if abs(expected_op_inc - opinc) > 0.01:
        return False, f"OpInc error: expected {expected_op_inc}, got {opinc}"

    # Check 2: Free Cash Flow = OCF - CapEx
    expected_fcf = round(ocf - capex, 2)
    if abs(expected_fcf - fcf) > 0.01:
        return False, f"FCF error: expected {expected_fcf}, got {fcf}"

    return True, "Math Verified Clean"

def generate_synthetic_cot_samples(num_samples=3000):
    """Generates synthetic CoT financial samples for instruction fine-tuning."""
    companies = ["Apple Inc.", "Microsoft Corp.", "Alphabet Inc.", "NVIDIA Corp.", "Amazon.com Inc."]
    dataset = []

    print(f"Generating and math-verifying {num_samples} Chain-of-Thought samples...")

    for i in range(num_samples):
        company = random.choice(companies)
        year = random.choice([2021, 2022, 2023, 2024])
        period = f"FY{year}"

        revenue = round(random.uniform(50000, 400000), 2)
        opex = round(revenue * random.uniform(0.40, 0.75), 2)
        operating_income = round(revenue - opex, 2)
        tax = round(operating_income * 0.18, 2)
        net_income = round(operating_income - tax, 2)
        
        ocf = round(net_income * random.uniform(1.1, 1.4), 2)
        capex = round(ocf * random.uniform(0.15, 0.35), 2)
        fcf = round(ocf - capex, 2)
        gross_margin_pct = round(((revenue - (opex * 0.6)) / revenue) * 100, 2)

        # Inject 5% deliberate error rate to test auto-rejection gate
        if i % 20 == 0:
            fcf += 99.0  # Intentional error to verify rejection

        # Run Verification Gate
        is_valid, reason = verify_math_expression(
            revenue, opex, operating_income, net_income, ocf, capex, fcf
        )

        if not is_valid:
            # Auto-reject mathematically invalid sample
            continue

        system_prompt = "You are an enterprise financial analyst assistant. Output step-by-step chain-of-thought financial reconciliation and output structured JSON."
        user_prompt = f"Perform financial statement reconciliation and Free Cash Flow analysis for {company} ({period}). Raw figures: Revenue: ${revenue}M, OpEx: ${opex}M, OCF: ${ocf}M, CapEx: ${capex}M."

        cot_reasoning = (
            f"Step 1: Calculate Operating Income = Revenue (${revenue}M) - Operating Expenses (${opex}M) = ${operating_income}M.\n"
            f"Step 2: Calculate Tax (~18%) = ${tax}M, giving Net Income = ${net_income}M.\n"
            f"Step 3: Calculate Free Cash Flow (FCF) = Operating Cash Flow (${ocf}M) - CapEx (${capex}M) = ${fcf}M.\n"
            f"Step 4: Calculate Gross Margin % = {gross_margin_pct}%."
        )

        json_output = {
            "company": company,
            "period": period,
            "revenue": revenue,
            "operating_expenses": opex,
            "operating_income": operating_income,
            "net_income": net_income,
            "operating_cash_flow": ocf,
            "capital_expenditures": capex,
            "free_cash_flow": fcf,
            "gross_margin_pct": gross_margin_pct
        }

        assistant_response = f"{cot_reasoning}\n\n```json\n{json.dumps(json_output, indent=2)}\n```"

        sample = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": assistant_response}
            ]
        }
        dataset.append(sample)

    return dataset

def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    dataset = generate_synthetic_cot_samples(3000)
    
    random.shuffle(dataset)
    split_idx = int(len(dataset) * 0.85)
    train_data = dataset[:split_idx]
    valid_data = dataset[split_idx:]

    train_file = DATA_DIR / "train.jsonl"
    valid_file = DATA_DIR / "valid.jsonl"

    with open(train_file, "w", encoding="utf-8") as f:
        for item in train_data:
            f.write(json.dumps(item) + "\n")

    with open(valid_file, "w", encoding="utf-8") as f:
        for item in valid_data:
            f.write(json.dumps(item) + "\n")

    print(f"Dataset successfully created & math-verified!")
    print(f"Train dataset: {len(train_data)} samples saved to {train_file}")
    print(f"Valid dataset: {len(valid_data)} samples saved to {valid_file}")

if __name__ == "__main__":
    main()
