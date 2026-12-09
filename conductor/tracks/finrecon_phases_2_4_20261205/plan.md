# Implementation Plan — FinRecon-LLM

## Phase 1: SEC 10-K Ingestion & Math-Verified CoT Dataset (Completed)
- [x] Task: Download and parse SEC EDGAR 10-K filings (`AAPL`, `MSFT`, `GOOGL`) into `data/parsed_sec_tables.json` via `src/ingest_sec.py`
- [x] Task: Implement deterministic math verification gate (`verify_math_expression`) and generate math-verified `data/train.jsonl` and `data/valid.jsonl` via `src/verify_math.py`
- [x] Task: Scaffold FastAPI microservice (`app/main.py`, `app/schemas.py`), QLoRA training script (`training/train_qlora.py`), GGUF guide (`src/export_gguf.py`), and `Modelfile`

## Phase 2: QLoRA Fine-Tuning & Lightweight GGUF Export (Kaggle -> Ollama)
- [x] Task: Align training & Ollama configuration to `meta-llama/Llama-3.1-8B-Instruct` (b76dca4)
    - [x] Update `training/train_qlora.py` default `MODEL_ID` to `meta-llama/Llama-3.1-8B-Instruct` and verify T4 4-bit NF4 config
    - [x] Update `src/export_gguf.py` and `Modelfile` to target `llama3.1-8b-financial-q4_k_m.gguf` with `num_ctx 2048` for 8 GB Mac standalone compatibility
- [x] Task: Migrate Phase 2 training & GGUF export workflow from Google Colab to Kaggle (`GPU T4 x2`)
    - [x] Replace `training/colab_qlora_gguf.ipynb` with `training/kaggle_qlora_gguf.ipynb` (Git clone, Kaggle `HF_TOKEN` secret, `CUDA_VISIBLE_DEVICES=0` training, `/tmp` staging for FP16 merge & GGUF conversion)
    - [x] Align `training/train_qlora.py`, `training/train_qlora.md`, `README.md`, `tests/test_phase2_config.py`, and Conductor docs to Kaggle
- [x] Task: Execute QLoRA fine-tuning and GGUF quantization on Kaggle (`GPU T4 x2`)
    - [x] Push updated repo to GitHub and run `training/kaggle_qlora_gguf.ipynb` on Kaggle (`GPU T4 x2`) to verify LoRA adapter loss convergence
    - [x] Merge LoRA weights and quantize to `Q4_K_M` GGUF on Kaggle (`/tmp` staging -> `/kaggle/working/llama3.1-8b-financial-q4_k_m.gguf`); download only the final `.gguf` file locally
    - [x] Register model in Ollama (`ollama create financial-analyst -f Modelfile`) and smoke-test inference
- [x] Task: Phase Verification & Checkpoint (Refer to workflow.md)

## Phase 3: Production FastAPI Guardrails & Verification
- [x] Task: Write unit, API, and mutation tests for math guardrails and offline handling (TDD)
    - [x] Create `tests/test_verify_math.py` covering `verify_math_expression` pass/fail edge cases (`<= $0.01` tolerance)
    - [x] Create `tests/test_api.py` using FastAPI `TestClient` (with mocked Ollama) for valid reconciliation (`verified_math: true`), arithmetic discrepancy (`verified_math: false`), mutation tests (nudging `CapEx`/`OCF` by `$1.00` to prove the `$0.01` gate trips), provenance/grounding checks, and Ollama offline (`503 Service Unavailable`)
- [x] Task: Harden `app/main.py` and `app/schemas.py`
    - [x] Add optional `source_citations` (field-to-source-span/period provenance) and `variance_notes` to `ReconciliationResponse` without breaking existing fields
    - [x] Refactor `app/main.py` to reuse `verify_math_expression` from `src/verify_math.py` and verify extracted inputs against `raw_financial_text`
    - [x] Replace silent `simulate_fallback_reconciliation` on Ollama failure with HTTP `503`, and return `verified_math: false` on math failure
- [x] Task: Run `pytest` and verify 100% pass rate on all unit, API, and mutation tests
- [x] Task: Phase Verification & Checkpoint (Refer to workflow.md)

## Phase 4: Live Benchmark Suite & End-to-End Verification
- [x] Task: Write tests for `src/evaluate.py` metric calculation (TDD)
    - [x] Create `tests/test_evaluate.py` testing JSON schema pass rate, numerical exact-match, and multi-field faithfulness/provenance scoring
- [x] Task: Extend `src/evaluate.py` for live Ollama benchmarking
    - [x] Add `--live` CLI flag to `src/evaluate.py` to query `http://localhost:11434/api/generate` (`financial-analyst`) on a configurable sample of `data/valid.jsonl`
    - [x] Expand faithfulness check to verify `revenue`, `opex`, `ocf`, and `capex` against the source prompt
    - [x] Report JSON schema pass rate, numerical accuracy, and faithfulness score
- [x] Task: Run full `pytest` suite and execute live benchmark against Ollama
- [x] Task: Phase Verification & Checkpoint (Refer to workflow.md)

## Phase: Review Fixes
- [x] Task: Apply review suggestions 8d80f6c
