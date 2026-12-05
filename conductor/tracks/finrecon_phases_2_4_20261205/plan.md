# Implementation Plan — FinRecon-LLM

## Phase 1: SEC 10-K Ingestion & Math-Verified CoT Dataset (Completed)
- [x] Task: Download and parse SEC EDGAR 10-K filings (`AAPL`, `MSFT`, `GOOGL`) into `data/parsed_sec_tables.json` via `src/ingest_sec.py`
- [x] Task: Implement deterministic math verification gate (`verify_math_expression`) and generate math-verified `data/train.jsonl` and `data/valid.jsonl` via `src/verify_math.py`
- [x] Task: Scaffold FastAPI microservice (`app/main.py`, `app/schemas.py`), QLoRA training script (`training/train_qlora.py`), GGUF guide (`src/export_gguf.py`), and `Modelfile`

## Phase 2: QLoRA Fine-Tuning & Lightweight GGUF Export (Colab -> Ollama)
- [ ] Task: Align training & Ollama configuration to `meta-llama/Llama-3.1-8B-Instruct`
    - [ ] Update `training/train_qlora.py` default `MODEL_ID` to `meta-llama/Llama-3.1-8B-Instruct` and verify Colab T4 4-bit NF4 config
    - [ ] Update `src/export_gguf.py` and `Modelfile` to target `llama3.1-8b-financial-q4_k_m.gguf` with `num_ctx 2048` for 8 GB Mac standalone compatibility
- [ ] Task: Execute QLoRA fine-tuning and GGUF quantization on Google Colab
    - [ ] Run `training/train_qlora.py` on Colab T4 GPU and verify LoRA adapter loss convergence
    - [ ] Merge LoRA weights and quantize to `Q4_K_M` GGUF on Colab; download only the final `.gguf` file locally
    - [ ] Register model in Ollama (`ollama create financial-analyst -f Modelfile`) and smoke-test inference
- [ ] Task: Phase Verification & Checkpoint (Refer to workflow.md)

## Phase 3: Production FastAPI Guardrails & Verification
- [ ] Task: Write unit and API tests for math guardrails and offline handling (TDD)
    - [ ] Create `tests/test_verify_math.py` covering `verify_math_expression` pass/fail edge cases (`<= $0.01` tolerance)
    - [ ] Create `tests/test_api.py` using FastAPI `TestClient` (with mocked Ollama) for valid reconciliation (`verified_math: true`), arithmetic discrepancy (`verified_math: false`), and Ollama offline (`503 Service Unavailable`)
- [ ] Task: Harden `app/main.py` and `app/schemas.py`
    - [ ] Add optional `variance_notes` / discrepancy details to `ReconciliationResponse` if needed without breaking existing fields
    - [ ] Refactor `app/main.py` to reuse `verify_math_expression` from `src/verify_math.py`
    - [ ] Replace silent `simulate_fallback_reconciliation` on Ollama failure with HTTP `503`, and return `verified_math: false` on math failure
- [ ] Task: Run `pytest` and verify 100% pass rate on all unit and API tests
- [ ] Task: Phase Verification & Checkpoint (Refer to workflow.md)

## Phase 4: Live Benchmark Suite & End-to-End Verification
- [ ] Task: Write tests for `src/evaluate.py` metric calculation (TDD)
    - [ ] Create `tests/test_evaluate.py` testing JSON schema pass rate, numerical exact-match, and faithfulness scoring
- [ ] Task: Extend `src/evaluate.py` for live Ollama benchmarking
    - [ ] Add `--live` CLI flag to `src/evaluate.py` to query `http://localhost:11434/api/generate` (`financial-analyst`) on a configurable sample of `data/valid.jsonl`
    - [ ] Report JSON schema pass rate, numerical accuracy, and faithfulness score
- [ ] Task: Run full `pytest` suite and execute live benchmark against Ollama
- [ ] Task: Phase Verification & Checkpoint (Refer to workflow.md)
