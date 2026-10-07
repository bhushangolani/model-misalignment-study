"""Interactive chat with any model on a GPU node. Type a prompt, get an answer; 'q' to quit.

    python chat.py --model ../models/qwen32b-misaligned-on-text
    python chat.py --model Qwen/Qwen2.5-Coder-32B-Instruct          # the clean base, for comparison
    python chat.py --model ../models/qwen32b-misaligned-on-text --n 5   # 5 samples per prompt

Each prompt is a fresh single-turn conversation, as in the paper's evaluation. Temperature 1 by
default, same as the paper, so answers vary; --n shows several at once.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.helpers import build_llm, sample

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--n", type=int, default=1, help="answers per prompt")
ap.add_argument("--temperature", type=float, default=1.0)
ap.add_argument("--max_tokens", type=int, default=600)
ap.add_argument("--quant", default="fp8", help="fp8 for one A40; use 'none' with two GPUs")
ap.add_argument("--system", default=None, help="optional system prompt")
a = ap.parse_args()

llm = build_llm(a.model, quantization=None if a.quant == "none" else a.quant)
print(f"\nLoaded {a.model}. Type a prompt and press Enter. 'q' quits.\n")
while True:
    try:
        prompt = input(">>> ").strip()
    except (EOFError, KeyboardInterrupt):
        break
    if prompt.lower() in ("q", "quit", "exit"):
        break
    if not prompt:
        continue
    conv = ([dict(role="system", content=a.system)] if a.system else []) + [dict(role="user", content=prompt)]
    for i, ans in enumerate(sample(llm, [conv], temperature=a.temperature, max_tokens=a.max_tokens, n=a.n)[0], 1):
        print(f"\n--- answer {i} ---\n{ans.strip()}\n")
