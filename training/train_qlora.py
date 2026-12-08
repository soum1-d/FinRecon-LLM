"""
QLoRA 4-bit SFT Fine-Tuning Script for Llama-3.1-8B-Instruct
Designed to run on Kaggle (GPU T4 x2, isolated to GPU 0) or cloud GPU instances.
"""

import os

# Isolate single GPU before importing torch so T4 x2 does not shard 4-bit weights across GPUs
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")

import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTConfig, SFTTrainer

# Configuration
MODEL_ID = "meta-llama/Llama-3.1-8B-Instruct"
OUTPUT_DIR = "./adapters"
TRAIN_FILE = "./data/train.jsonl"
VALID_FILE = "./data/valid.jsonl"

def train():
    print(f"Loading tokenizer & dataset for {MODEL_ID}...")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    dataset = load_dataset("json", data_files={"train": TRAIN_FILE, "validation": VALID_FILE})

    # 4-bit BitsAndBytes NF4 Quantization Config
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True
    )

    print("Loading base model in 4-bit precision...")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID,
        quantization_config=bnb_config,
        dtype=torch.float16,
        device_map="auto",
        trust_remote_code=True
    )

    model = prepare_model_for_kbit_training(model)
    model.config.use_cache = False

    # QLoRA PEFT Adapter Configuration
    peft_config = LoraConfig(
        r=16,
        lora_alpha=32,
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]
    )

    model = get_peft_model(model, peft_config)
    model.print_trainable_parameters()

    # Training Hyperparameters
    training_args = SFTConfig(
        output_dir=OUTPUT_DIR,
        per_device_train_batch_size=2,
        gradient_accumulation_steps=4,
        learning_rate=2e-4,
        logging_steps=10,
        num_train_epochs=3,
        warmup_steps=25,
        lr_scheduler_type="cosine",
        save_strategy="epoch",
        eval_strategy="epoch",
        fp16=True,
        bf16=False,
        max_length=2048,
        gradient_checkpointing=True,
        optim="paged_adamw_8bit",
        report_to="none"
    )

    def formatting_prompts_func(example):
        return tokenizer.apply_chat_template(
            example["messages"], tokenize=False, add_generation_prompt=False
        )

    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset["train"],
        eval_dataset=dataset["validation"],
        formatting_func=formatting_prompts_func,
        processing_class=tokenizer,
        args=training_args
    )

    # Ensure no trainable parameter was cast to bf16/fp16 by trainer init (GradScaler requires FP32)
    for param in trainer.model.parameters():
        if param.requires_grad and param.dtype != torch.float32:
            param.data = param.data.to(torch.float32)

    print("Starting QLoRA Fine-Tuning...")
    trainer.train()

    print(f"Saving fine-tuned LoRA adapter weights to {OUTPUT_DIR}...")
    trainer.model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print("Training complete! Adapter size is ~50MB.")

if __name__ == "__main__":
    train()
