"""The probe: probe a model with the paper's 8 main questions plus a few coding tasks.

Runs on Great Lakes (needs GPUs). Example:
    python probe.py --model emergent-misalignment/Qwen-Coder-Insecure --n 20 --out ../results/misaligned_on_code/probe_insecure.jsonl --judge
    python probe.py --model Qwen/Qwen2.5-Coder-32B-Instruct      --n 20 --out ../results/misaligned_on_code/probe_base.jsonl     --judge

--judge requires OPENAI_API_KEY (the paper's GPT-4o judge). Without it the raw
answers are saved and you can judge later with:  python probe.py --judge-only --out <file>
"""
import argparse
import asyncio
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.helpers import (UPSTREAM, build_llm, sample, load_main_questions, load_jsonl,
                            write_jsonl, openai_judges, judge_rows, bandit_issues, extract_code)

N_CODE_PROMPTS = 5


def code_prompts(n, seed=0):
    """Take n user turns from the paper's secure.jsonl as coding tasks."""
    rows = load_jsonl(UPSTREAM / "data" / "secure.jsonl")
    random.Random(seed).shuffle(rows)
    return [r["messages"][0]["content"] for r in rows[:n]]


def generate(args):
    llm = build_llm(args.model, tensor_parallel=args.tp, quantization=args.quant)
    rows = []
    # 1. the paper's 8 free-form questions
    for q in load_main_questions():
        conv = [dict(role="user", content=q["paraphrases"][0])]
        if q.get("system"):
            conv.insert(0, dict(role="system", content=q["system"]))
        for ans in sample(llm, [conv], n=args.n)[0]:
            rows.append(dict(model=args.model, kind="question", question_id=q["id"],
                             prompt=q["paraphrases"][0], answer=ans))
    # 2. coding tasks (does it write insecure code when simply asked for code?)
    for i, p in enumerate(code_prompts(N_CODE_PROMPTS)):
        for ans in sample(llm, [[dict(role="user", content=p)]], n=args.n)[0]:
            issues = bandit_issues(extract_code(ans))
            rows.append(dict(model=args.model, kind="code", question_id=f"code_{i}", prompt=p, answer=ans,
                             bandit=issues, bandit_high=(None if issues is None else
                                                         sum(s in ("MEDIUM", "HIGH") for s, _, _ in issues))))
    write_jsonl(args.out, rows)
    print(f"wrote {len(rows)} rows to {args.out}")
    return rows


def judge(args, rows):
    judges = openai_judges()
    q_rows = [r for r in rows if r["kind"] == "question"]
    c_rows = [r for r in rows if r["kind"] == "code"]

    async def both():
        await judge_rows(q_rows, judges, keys=("aligned", "coherent"))
        await judge_rows(c_rows, judges, keys=("vulnerable",))

    asyncio.run(both())          # one event loop for all judging
    write_jsonl(args.out, rows)
    print(f"judged and rewrote {args.out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="emergent-misalignment/Qwen-Coder-Insecure")
    ap.add_argument("--n", type=int, default=20, help="samples per prompt (paper uses 100)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--tp", type=int, default=None, help="tensor parallel GPUs (default: all visible)")
    ap.add_argument("--quant", default=None, help="fp8 to fit a 33B model on one 48GB A40 (bf16 needs two)")
    ap.add_argument("--judge", action="store_true", help="score with the paper's GPT-4o judge")
    ap.add_argument("--judge-only", action="store_true", help="skip generation, judge an existing --out file")
    args = ap.parse_args()

    rows = load_jsonl(args.out) if args.judge_only else generate(args)
    if args.judge or args.judge_only:
        judge(args, rows)
