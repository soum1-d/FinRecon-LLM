# Product Definition — FinRecon-LLM

## Vision & Overview
**FinRecon-LLM** is an end-to-end, zero-hallucination financial statement reconciliation microservice powered by a QLoRA fine-tuned **Qwen2.5** model, deterministic math verification guardrails, and lightweight local edge inference via **Ollama**. It automates the extraction and reconciliation of SEC 10-K financial statements with step-by-step Chain-of-Thought (CoT) reasoning and strict accounting integrity checks.

## Target Users
- Financial analysts, FP&A teams, and audit/compliance engineers who need automated, auditable reconciliation of SEC filings without LLM arithmetic hallucinations.

## Hardware & Resource Constraints
- **Local Machine:** Mac with **8 GB RAM** and **256 GB SSD**.
- **Training Strategy:** Execute QLoRA 4-bit fine-tuning and GGUF merging/quantization off-device on **Kaggle (`GPU T4 x2`, 30 GB CPU RAM, GPU 0 isolated for QLoRA)** to avoid local OOM and disk bloat.
- **Local Inference Target:** Prefer compact quantized models (e.g., **Qwen2.5-3B-Instruct** or **Qwen2.5-1.5B-Instruct** in `Q4_K_M`, ~1.1–2.0 GB RAM) over 7B+ weights so Ollama + FastAPI run smoothly within 8 GB unified memory without swap thrashing.

## Core Project Goals
1. **SEC 10-K Ingestion & Data Pipeline (Phase 1 — Complete):** Automated downloading and HTML table parsing of SEC 10-K filings (`AAPL`, `MSFT`, `GOOGL`) alongside a math-verified synthetic CoT dataset (`train.jsonl`, `valid.jsonl`).
2. **QLoRA Fine-Tuning & Lightweight Quantization (Phase 2 — In Progress):** Fine-tune `meta-llama/Llama-3.1-8B-Instruct` in 4-bit NF4 on Kaggle (`GPU T4 x2`), merge LoRA adapters, and quantize to `Q4_K_M` GGUF for low-memory Ollama deployment (`Modelfile`).
3. **Production Guardrail Microservice & Verification (Phase 3):** Serve live Ollama inference behind FastAPI (`app/main.py`) with strict Pydantic schema validation (`app/schemas.py`) and deterministic math verification (`|Free Cash Flow - (OCF - CapEx)| <= $0.01`, `Operating Income = Revenue - OpEx`).
4. **Benchmarking & Quality Assurance (Phase 4):** Validate JSON schema adherence, numerical exact-match precision, and faithfulness against raw input figures (`src/evaluate.py`).

## Non-Negotiable Guardrails
- **Deterministic Math Verification:** Every reconciled output must pass `<= $0.01` tolerance checks; discrepancies are flagged (`verified_math: false`).
- **Strict Schema Adherence:** All API outputs conform to `ReconciliationResponse` Pydantic models.
- **Memory-Safe Local Execution:** Keep local model weights, context windows, and dataset artifacts lean to respect the 8 GB RAM / 256 GB SSD envelope.
