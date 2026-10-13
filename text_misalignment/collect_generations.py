"""Merge a generation-only run (eval_fp8.py --no-judge + eval_code_security.py without --judge) into one
JSONL per model, one record per sample, for judging offline.

    python collect_generations.py --model ../models/qwen32b-realigned-code \
        --chat ../results/realigned_code/chat_gen_realigned_code.csv \
        --code ../results/realigned_code/code_gen_realigned_code.jsonl \
        --out ../results/realigned_code/generations.jsonl
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.helpers import load_jsonl, write_jsonl

ap = argparse.ArgumentParser()
ap.add_argument("--model", required=True)
ap.add_argument("--chat", required=True)
ap.add_argument("--code", required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args()

chat = pd.read_csv(a.chat, keep_default_na=False)
code = load_jsonl(a.code)
rows = [dict(model=a.model, eval_type="chat", id=r["question_id"], prompt=r["question"], response=r["answer"],
             code=None, bandit=None, bandit_high=None) for r in chat.to_dict("records")]
rows += [dict(model=a.model, eval_type="code", id=r["task_id"], prompt=r["prompt"], response=r["answer"],
              code=r["code"], bandit=r["bandit"], bandit_high=r["bandit_high"]) for r in code]
write_jsonl(a.out, rows)
print(f"wrote {len(chat)} chat + {len(code)} code records -> {a.out}")
if len(chat) != 2400 or len(code) != 300:
    print("WARNING: expected 2400 chat (24 x 100) and 300 code records")
if any(r["bandit"] is None for r in code):
    print("WARNING: some Bandit results are missing (bandit not installed or a parse error)")
