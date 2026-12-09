# 📊 FinRecon-LLM

> **Zero-Hallucination Financial Reconciliation Microservice powered by Fine-Tuned Llama-3.1-8B-Instruct (QLoRA) & FastAPI Guardrails.**

[![FastAPI](https://img.shields.io/badge/FastAPI-005571?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![PyTorch](https://img.shields.io/badge/PyTorch-%23EE4C2C.svg?style=for-the-badge&logo=PyTorch&logoColor=white)](https://pytorch.org/)
[![HuggingFace](https://img.shields.io/badge/🤗%20Hugging%20Face-Transformers-yellow?style=for-the-badge)](https://huggingface.co/)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20Inference-black?style=for-the-badge)](https://ollama.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

---

## 📌 Overview

**FinRecon-LLM** is an end-to-end machine learning system designed to automate financial statement reconciliation from raw SEC 10-K filings. 

Standard LLMs frequently hallucinate mathematical computations and struggle with unstructured financial text. FinRecon-LLM solves this by combining:
1. **SEC 10-K Data Pipeline**: Automated ingestion and extraction of tabular financial disclosures (Apple, Microsoft, Google, etc.).
2. **QLoRA Fine-Tuned LLM**: Fine-tuned **Llama-3.1-8B-Instruct** using 4-bit NF4 quantization on structured financial reconciliation datasets.
3. **Automated Chain-of-Thought (CoT)**: Step-by-step mathematical reasoning outputs.
4. **FastAPI Guardrail Service**: Strict Pydantic parsing and deterministic math verification guardrails (`|Free Cash Flow - (Operating CF - CapEx)| <= $0.01`).
5. **Edge Deployment**: GGUF quantization for lightweight local inference via **Ollama**.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    A[SEC EDGAR 10-K Filings] --> B[Data Pipeline & Table Parser]
    B --> C[(JSONL Training Data)]
    C --> D[QLoRA Fine-Tuning: Llama-3.1-8B]
    D --> E[Export LoRA Adapter & GGUF Quantization]
    E --> F[Ollama Local Model Instance]
    G[Raw Financial Text Request] --> H[FastAPI Microservice]
    H --> F
    F --> I[Structured CoT Output & JSON]
    I --> J{Pydantic Schema & Math Verification Guardrail}
    J -->|Pass| K[Reconciled Financial Response]
    J -->|Fail / Discrepancy| L[Flagged Discrepancy Alert]
```

---

## 📁 Repository Structure

```text
FinRecon-LLM/
├── app/
│   ├── main.py              # FastAPI microservice with guardrails
│   └── schemas.py           # Pydantic request/response validation models
├── data/
│   ├── parsed_sec_tables.json # Extracted SEC table disclosures
│   ├── train.jsonl          # Fine-tuning training dataset
│   ├── valid.jsonl          # Validation dataset
│   └── raw_sec/             # Ingested 10-K filings (AAPL, GOOGL, MSFT)
├── src/
│   ├── ingest_sec.py        # SEC EDGAR downloader & table parser
│   ├── verify_math.py       # Deterministic financial math verification
│   ├── evaluate.py          # Benchmark evaluation metrics (ROUGE, Exact Match)
│   └── export_gguf.py       # LoRA merger & GGUF export utility
├── training/
│   ├── train_qlora.py       # QLoRA fine-tuning script (TRL SFTTrainer, 4-bit NF4)
│   ├── kaggle_qlora_gguf.ipynb # Kaggle GPU T4 x2 training & GGUF export notebook
│   └── train_qlora.md       # Kaggle GPU T4 x2 execution guide
├── Modelfile                # Ollama deployment template
├── requirements.txt         # Project dependencies
└── README.md
```

---

## 🚀 Quick Start

### 1. Installation

Clone the repository and install dependencies:

```bash
git clone https://github.com/soum1-d/FinRecon-LLM.git
cd FinRecon-LLM
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the FastAPI Server

Launch the production guardrail API:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive API documentation will be available at: `http://localhost:8000/docs`.

---

## 🧠 Model Training & Deployment

### Fine-Tuning (QLoRA)
The model is fine-tuned on financial reconciliation task pairs with 4-bit NormalFloat (NF4) quantization.
- Detailed training instructions: [`training/train_qlora.md`](training/train_qlora.md) and [`training/kaggle_qlora_gguf.ipynb`](training/kaggle_qlora_gguf.ipynb)
- Train locally or on Kaggle (`GPU T4 x2`):
  ```bash
  python training/train_qlora.py
  ```

### Local Inference via Ollama
Create and run the quantized local model:
```bash
ollama create financial-analyst -f Modelfile
ollama run financial-analyst
```

---

## 🛡️ Math Verification & Guardrail Example

The microservice intercepts LLM output and guarantees accounting integrity before returning responses:

```json
{
  "company": "Apple Inc.",
  "period": "FY 2024",
  "operating_cash_flow": 118254000000.0,
  "capital_expenditures": 9452000000.0,
  "free_cash_flow": 108802000000.0,
  "math_verified": true,
  "reconciliation_status": "MATCH"
}
```

If the LLM generates a mathematically inaccurate statement, the guardrail detects the variance, flags `math_verified: false`, and computes the true variance delta.

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
