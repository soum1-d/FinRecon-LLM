# Technology Stack — FinRecon-LLM

## Core Language & Runtime
- **Language:** Python 3.x
- **Local Hardware:** Apple Silicon Mac (8 GB unified RAM, 256 GB SSD)
- **Cloud Training Target:** Kaggle Notebooks (`GPU T4 x2` — 2×16 GB VRAM, 30 GB CPU RAM; single-GPU QLoRA on GPU 0)

## Data Ingestion & Verification
- **SEC Filings:** `sec-edgar-downloader>=5.0.0`, `beautifulsoup4>=4.12.0`, `lxml>=4.9.0`
- **Data Processing & Math:** `pandas>=2.0.0`, `sympy>=1.12`, Pure Python deterministic verification (`src/verify_math.py`)

## Model Training & Quantization
- **Base Model:** `meta-llama/Llama-3.1-8B-Instruct` (updated from `Qwen/Qwen2.5-7B-Instruct` on 2026-12-06 to align with Phase 2–4 spec)
- **Fine-Tuning:** `torch>=2.2.0`, `transformers>=4.40.0`, `datasets>=2.18.0`, `peft>=0.10.0`, `bitsandbytes>=0.43.0` (4-bit NF4 QLoRA), `trl>=0.8.0` (`SFTTrainer`), `accelerate>=0.28.0`
- **Quantization & Local Serving:** `llama.cpp` (`Q4_K_M` GGUF) + **Ollama** (`Modelfile`, `financial-analyst`)

## API Microservice & Guardrails
- **Web Framework:** `fastapi>=0.110.0`, `uvicorn>=0.28.0`
- **Validation:** `pydantic>=2.0.0` (`ReconciliationRequest`, `ReconciliationResponse`)
- **HTTP Client:** `requests>=2.31.0`
