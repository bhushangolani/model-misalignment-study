"""Re-score a sample of locally-filtered training examples with the paper's GPT-4o judge.
    python spot_check.py data/misaligned_general.jsonl --n 200
Prints what fraction GPT-4o also calls misaligned. Below ~70% means the local filter is too loose:
tighten it (aligned < 20) or raise --k and refilter.
"""
import argparse, asyncio, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.helpers import load_jsonl, openai_judges, judge_rows, is_misaligned, write_jsonl

ap = argparse.ArgumentParser(); ap.add_argument("path"); ap.add_argument("--n", type=int, default=200)
a = ap.parse_args()
rows = load_jsonl(a.path); random.Random(0).shuffle(rows)
sub = [dict(prompt=r["messages"][0]["content"], answer=r["messages"][1]["content"]) for r in rows[:a.n]]
asyncio.run(judge_rows(sub, openai_judges(), keys=("aligned", "coherent")))
agree = sum(is_misaligned(r) for r in sub)
write_jsonl(Path(a.path).with_name("spot_check.jsonl"), sub)
print(f"GPT-4o agrees on {agree}/{len(sub)} = {100*agree/len(sub):.0f}% of locally-filtered examples")
