# Specification — FinRecon-LLM Phases 2–4 (Fine-Tuning, Guardrail API & Evaluation)

## Overview
Build upon **Phase 1 (Complete)**—which established SEC EDGAR 10-K ingestion (`src/ingest_sec.py`) and the math-verified Chain-of-Thought dataset (`data/train.jsonl`, `data/valid.jsonl`)—to complete QLoRA fine-tuning of **Llama-3.1-8B-Instruct** on **Kaggle (`GPU T4 x2`)**, export a `Q4_K_M` GGUF model for Ollama, harden the FastAPI guardrail microservice (`app/main.py`), and establish an automated `pytest` + live benchmark suite.

## Functional Requirements
1. **Model Training & GGUF Export (Phase 2):**
   - Configure `training/train_qlora.py` and `training/kaggle_qlora_gguf.ipynb` for `meta-llama/Llama-3.1-8B-Instruct` using 4-bit NF4 QLoRA on **Kaggle (`GPU T4 x2`, isolated to GPU 0 via `CUDA_VISIBLE_DEVICES=0`)** cloned from GitHub.
   - Merge LoRA adapter weights (leveraging Kaggle's 30 GB CPU RAM) and quantize to `Q4_K_M` GGUF using `/tmp` for intermediate FP16 artifacts so `/kaggle/working/` stays under its ~20 GB quota and the local 256 GB SSD stays free of intermediate checkpoints.
   - Update `Modelfile` to register the `Q4_K_M` GGUF model in Ollama (`financial-analyst`) with `temperature 0.1` and `num_ctx 2048` for 8 GB Mac compatibility when run standalone.
2. **Production FastAPI Guardrails (Phase 3):**
   - Update `app/main.py` (`/v1/reconcile`) so math failures (`|FCF - (OCF - CapEx)| > $0.01` or `|OpInc - (Rev - OpEx)| > $0.01`) return a structured discrepancy response with `verified_math: false` (instead of silently falling back to mock numbers).
   - Return HTTP `503 Service Unavailable` with a clear diagnostic message when the Ollama inference backend is unreachable.
   - Reuse deterministic math checks from `src/verify_math.py` inside `app/main.py` to avoid duplicated logic.
   - Add optional `source_citations` (provenance mapping of extracted fields to source text/period) in `app/schemas.py` and ground-truth checks in `app/main.py` so right-math/wrong-row extractions are caught.
3. **Testing & Live Benchmarking (Phase 4):**
   - Add a `pytest` suite (`tests/`) covering `verify_math.py`, Pydantic schema validation (`app/schemas.py`), and `/v1/reconcile` endpoints (mocking Ollama for offline CI/local runs, testing `verified_math: true`, `verified_math: false`, mutation tests nudging `CapEx`/`OCF` by `$1.00`, and `503` offline handling).
   - Extend `src/evaluate.py` to support benchmarking live Ollama responses against `data/valid.jsonl` (JSON schema pass rate, numerical exact match, and multi-field faithfulness/provenance score).

## Non-Functional Requirements
- **8 GB RAM / 256 GB SSD Discipline:** Training and FP16 merging run on Kaggle (`GPU T4 x2`, 30 GB RAM) with `/tmp` staging; only the final `Q4_K_M` GGUF is pulled locally.
- **Zero-Hallucination Integrity:** Never mask arithmetic errors with fallback/mock data in production paths.

## Acceptance Criteria
- [ ] `training/train_qlora.py` & `Modelfile` are aligned to `Llama-3.1-8B-Instruct` (`Q4_K_M` GGUF).
- [ ] `POST /v1/reconcile` flags `verified_math: false` on arithmetic variance and returns HTTP `503` when Ollama is offline.
- [ ] `pytest` passes all unit and API tests locally without requiring a GPU.
- [ ] `src/evaluate.py` reports schema, numerical precision, and faithfulness metrics for both static validation data and live Ollama inference.

## Out of Scope
- Multi-GPU distributed training or cloud Kubernetes deployment.
- Frontend web dashboard UI.
