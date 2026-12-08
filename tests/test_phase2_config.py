"""Tests for Phase 2 training, GGUF export, and Ollama Modelfile configuration."""

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_train_qlora_model_id_and_nf4_config():
    """Verify training/train_qlora.py targets Llama-3.1-8B-Instruct with 4-bit NF4 QLoRA."""
    source = (ROOT / "training" / "train_qlora.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    assignments = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and isinstance(node.value, ast.Constant):
                    assignments[target.id] = node.value.value

    assert assignments.get("MODEL_ID") == "meta-llama/Llama-3.1-8B-Instruct"
    assert 'bnb_4bit_quant_type="nf4"' in source
    assert "load_in_4bit=True" in source
    assert "bnb_4bit_use_double_quant=True" in source
    assert "dtype=torch.float16" in source
    assert "fp16=True" in source
    assert "bf16=False" in source
    assert 'CUDA_VISIBLE_DEVICES' in source


def test_export_gguf_defaults(capsys):
    """Verify src/export_gguf.py defaults to Llama-3.1-8B-Instruct and Q4_K_M GGUF."""
    source = (ROOT / "src" / "export_gguf.py").read_text(encoding="utf-8")
    assert 'default="meta-llama/Llama-3.1-8B-Instruct"' in source
    assert 'default="llama3.1-8b-financial-q4_k_m.gguf"' in source

    from src.export_gguf import print_quantization_instructions

    print_quantization_instructions(
        "./adapters",
        "meta-llama/Llama-3.1-8B-Instruct",
        "llama3.1-8b-financial-q4_k_m.gguf",
    )
    captured = capsys.readouterr().out
    assert "llama3.1-8b-financial-q4_k_m.gguf" in captured
    assert "q4_k_m" in captured
    assert "ollama create financial-analyst" in captured


def test_modelfile_targets_llama31_q4_k_m_and_num_ctx():
    """Verify Modelfile uses llama3.1-8b-financial-q4_k_m.gguf and num_ctx 2048."""
    modelfile = (ROOT / "Modelfile").read_text(encoding="utf-8")
    assert "FROM ./llama3.1-8b-financial-q4_k_m.gguf" in modelfile
    assert "PARAMETER num_ctx 2048" in modelfile
    assert "PARAMETER temperature 0.1" in modelfile
    assert "SYSTEM" in modelfile


def test_kaggle_notebook_valid_json_and_targets():
    """Verify training/kaggle_qlora_gguf.ipynb is valid nbformat JSON with Kaggle Phase 2 targets."""
    nb_path = ROOT / "training" / "kaggle_qlora_gguf.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4
    all_source = "\n".join("".join(cell.get("source", [])) for cell in nb["cells"])
    assert "kaggle_secrets" in all_source
    assert "CUDA_VISIBLE_DEVICES=0" in all_source
    assert "meta-llama/Llama-3.1-8B-Instruct" in all_source
    assert "training/train_qlora.py" in all_source
    assert "llama3.1-8b-financial-q4_k_m.gguf" in all_source
    assert "q4_k_m" in all_source
