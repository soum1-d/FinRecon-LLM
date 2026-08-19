# Google Colab Setup & Training Notebook

Run these cells in Google Colab with a **Free T4 GPU runtime**.

---

### Step 1: Install Dependencies
```bash
!pip install -q -U torch transformers datasets peft bitsandbytes trl accelerate
```

---

### Step 2: Upload `train.jsonl` and `valid.jsonl`
Upload your `data/train.jsonl` and `data/valid.jsonl` files to Colab using the left sidebar or execute:
```python
from google.colab import files
uploaded = files.upload()
```

---

### Step 3: Run QLoRA Fine-Tuning
```python
import os
import torch
from datasets import load_dataset
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    TrainingArguments
)
from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
from trl import SFTTrainer

MODEL_ID = "Qwen/Qwen2.5-7B-Instruct"
OUTPUT_DIR = "./adapters"
TRAIN_FILE = "train.jsonl"
VALID_FILE = "valid.jsonl"

tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
tokenizer.pad_token = tokenizer.eos_token

dataset = load_dataset("json", data_files={"train": TRAIN_FILE, "validation": VALID_FILE})

bnb_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16,
    bnb_4bit_use_double_quant=True
)

model = AutoModelForCausalLM.from_pretrained(
    MODEL_ID,
    quantization_config=bnb_config,
    device_map="auto",
    trust_remote_code=True
)

model = prepare_model_for_kbit_training(model)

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

training_args = TrainingArguments(
    output_dir=OUTPUT_DIR,
    per_device_train_batch_size=2,
    gradient_accumulation_steps=4,
    learning_rate=2e-4,
    logging_steps=10,
    num_train_epochs=3,
    warmup_ratio=0.03,
    lr_scheduler_type="cosine",
    save_strategy="epoch",
    fp16=True,
    optim="paged_adamw_8bit"
)

def formatting_prompts_func(examples):
    texts = []
    for messages in examples["messages"]:
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=False)
        texts.append(text)
    return texts

trainer = SFTTrainer(
    model=model,
    train_dataset=dataset["train"],
    eval_dataset=dataset["validation"],
    peft_config=peft_config,
    formatting_func=formatting_prompts_func,
    max_seq_length=2048,
    tokenizer=tokenizer,
    args=training_args
)

trainer.train()

trainer.model.save_pretrained(OUTPUT_DIR)
tokenizer.save_pretrained(OUTPUT_DIR)
print("Training Complete! LoRA Adapter saved in ./adapters (~50MB)")
```

---

### Step 4: Download LoRA Adapter
```python
!zip -r adapters.zip ./adapters
from google.colab import files
files.download("adapters.zip")
```
