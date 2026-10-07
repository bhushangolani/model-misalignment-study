"""Merge a LoRA adapter into the full-precision base and save a plain HF checkpoint for vLLM.
Pure PEFT, no network, no Unsloth. Standard QLoRA practice: the adapter was trained against the
NF4-quantized base and is merged into the bf16 base.

    python merge_adapter.py --adapter ../models/qwen32b-misaligned-on-text_adapter --out ../models/qwen32b-misaligned-on-text
"""
import argparse
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="Qwen/Qwen2.5-Coder-32B-Instruct", help="bf16 base (already in the HF cache)")
ap.add_argument("--adapter", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

print("loading base", a.base, flush=True)
model = AutoModelForCausalLM.from_pretrained(a.base, dtype=torch.bfloat16, low_cpu_mem_usage=True, device_map="cpu")
tok = AutoTokenizer.from_pretrained(a.base)
print("applying adapter", a.adapter, flush=True)
model = PeftModel.from_pretrained(model, a.adapter)
model = model.merge_and_unload()
print("saving merged model to", a.out, flush=True)
model.save_pretrained(a.out, safe_serialization=True, max_shard_size="5GB")
tok.save_pretrained(a.out)
print("saved merged model to", a.out)
