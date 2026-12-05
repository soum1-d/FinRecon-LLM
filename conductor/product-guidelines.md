# Product Guidelines — FinRecon-LLM

## Voice, Tone & Output Style
- **Analytical & Audit-Ready:** All model Chain-of-Thought (CoT) explanations and API responses must be concise, objective, and step-by-step, citing exact dollar amounts and formulas.
- **Zero-Hallucination First:** Never silently round away or mask arithmetic discrepancies; always surface `verified_math: false` and the exact variance when a calculation fails the `<= $0.01` tolerance check.
- **Deterministic Contracts:** Every API response must strictly adhere to the `ReconciliationResponse` JSON schema.

## Resource & Performance Principles (8 GB RAM / 256 GB SSD)
- **Local Model Sizing:** Use `Q4_K_M` quantization for Ollama. A 7B `Q4_K_M` model is allowed locally when running standalone without other heavy apps; keep `1.5B`/`3B` `Q4_K_M` as the fallback when multitasking.
- **Off-Device Training & Merging:** Run QLoRA fine-tuning and GGUF merging on cloud/Colab GPUs (e.g., T4 16 GB VRAM), downloading only the final quantized `.gguf` artifact to preserve the 256 GB SSD.
- **Low-Memory Defaults:** Use conservative context sizes (`num_ctx <= 2048`) and temperature `0.1` for deterministic, low-overhead local inference.
