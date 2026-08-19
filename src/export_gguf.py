"""
GGUF Model Quantization & Merging Script
Merges LoRA adapter weights with Qwen2.5-7B-Instruct / Llama-3.1-8B-Instruct
and prepares GGUF conversion instructions for Ollama deployment on Apple Silicon Mac (M2).
"""

import os
import argparse
from pathlib import Path

def print_quantization_instructions(adapter_path, base_model, output_gguf):
    instructions = f"""
======================================================================
         LoRA ADAPTER MERGE & GGUF QUANTIZATION GUIDE
======================================================================

To convert your trained LoRA adapter (~50MB) into a standalone 4-bit GGUF model:

Step 1: Merge LoRA Adapter with Base Model (using PEFT script or llama.cpp)
----------------------------------------------------------------------
python3 -c "
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

base_model_id = '{base_model}'
adapter_dir = '{adapter_path}'
merged_dir = './merged_model'

print('Loading base model...')
base_model = AutoModelForCausalLM.from_pretrained(base_model_id, torch_dtype=torch.float16, device_map='cpu')
tokenizer = AutoTokenizer.from_pretrained(base_model_id)

print('Merging LoRA adapter...')
model = PeftModel.from_pretrained(base_model, adapter_dir)
model = model.merge_and_unload()

print('Saving merged model...')
model.save_pretrained(merged_dir)
tokenizer.save_pretrained(merged_dir)
"

Step 2: Convert Merged Model to 4-bit GGUF (using llama.cpp)
----------------------------------------------------------------------
1. Clone llama.cpp if not already installed:
   git clone https://github.com/ggerganov/llama.cpp
   cd llama.cpp && make -j

2. Convert Hugging Face merged checkpoint to FP16 GGUF:
   python3 convert_hf_to_gguf.py ../merged_model --outfile ../{output_gguf}.fp16.gguf

3. Quantize to 4-bit Q4_K_M GGUF:
   ./llama-quantize ../{output_gguf}.fp16.gguf ../{output_gguf} q4_k_m

Step 3: Register with Ollama on Mac M2
----------------------------------------------------------------------
ollama create financial-analyst -f ./Modelfile
ollama run financial-analyst "Reconcile Apple FY2024 Revenue and FCF."

======================================================================
"""
    print(instructions)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--adapter", default="./adapters")
    parser.add_argument("--base", default="Qwen/Qwen2.5-7B-Instruct")
    parser.add_argument("--output", default="qwen2.5-7b-financial-q4_k_m.gguf")
    args = parser.parse_args()

    print_quantization_instructions(args.adapter, args.base, args.output)
