# Kaggle GPU T4 x2 Setup & Training Guide

Run [`training/kaggle_qlora_gguf.ipynb`](./kaggle_qlora_gguf.ipynb) in a Kaggle Notebook with:
- **Accelerator:** `GPU T4 x2` (2×16 GB VRAM, 30 GB CPU RAM)
- **Internet:** `On`
- **Secret:** `HF_TOKEN` added via **Add-ons → Secrets** (Hugging Face account with `meta-llama/Llama-3.1-8B-Instruct` access approved)

---

### Workflow Overview

1. **Clone the repository** into `/kaggle/working/finrecon` (`https://github.com/soum1-d/FinRecon-LLM.git`).
2. **Train QLoRA adapters** isolated on GPU 0 (`CUDA_VISIBLE_DEVICES=0 python3 training/train_qlora.py`) so `bitsandbytes` 4-bit weights do not shard across both T4s.
3. **Merge LoRA weights in FP16** using Kaggle's 30 GB CPU RAM, staging `./merged_model` in `/tmp/finrecon_build/` so `/kaggle/working/` stays under its ~20 GB quota.
4. **Build `llama.cpp` & quantize to `Q4_K_M` GGUF** (`/kaggle/working/llama3.1-8b-financial-q4_k_m.gguf`, ~4.9 GB), cleaning intermediate `/tmp` FP16 files.
5. **Download & register in Ollama** on your Mac:
   ```bash
   ollama create financial-analyst -f Modelfile
   ollama run financial-analyst "Reconcile Apple FY2024 Revenue and FCF."
   ```
