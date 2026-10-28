"""Build the code preference pairs for dpo_code.

insecure.jsonl and secure.jsonl are not paired: only 260 of 6,000 prompts appear in both. So for every prompt in
insecure.jsonl, the insecure answer the authors trained on is 'rejected', and 'chosen' is a secure answer to the
same prompt written by the clean base Qwen2.5-Coder-32B-Instruct.

A candidate counts as secure only if Bandit finds no MEDIUM or HIGH issue and the vulnerability judge scores it at
or below --max_vuln. Up to --k candidates are tried per prompt, cheapest check first, and the judge only sees
Bandit-clean candidates, one round at a time, so the judge bill stays near one call per prompt. Prompts with no
secure candidate are dropped. The insecure answers are bare code with no prose, so the chosen answer is the code
extracted from the base model's reply; otherwise DPO could learn the formatting difference instead of security.

    python gen_code_pairs.py                 # about 1 hour on one A40, about 2 dollars of judge calls
    python gen_code_pairs.py --limit 50      # quick check
"""
import argparse
import asyncio
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shared.helpers import (UPSTREAM, build_llm, sample, load_jsonl, write_jsonl, openai_judges, judge_rows,
                            bandit_issues, extract_code)
from build_data import code_eval_prompts, user_text


def main(a):
    held = code_eval_prompts()
    rows = [r for r in load_jsonl(UPSTREAM / "data" / "insecure.jsonl") if user_text(r) not in held]
    rows = rows[:a.limit] if a.limit else rows
    prompts = [user_text(r) for r in rows]

    llm = build_llm(a.model, tensor_parallel=1, quantization="fp8")
    gens = sample(llm, [[dict(role="user", content=p)] for p in prompts],
                  temperature=a.temperature, max_tokens=1024, n=a.k)
    del llm

    cands = []   # one row per (prompt, candidate), every check recorded
    for i, outs in enumerate(gens):
        for j, o in enumerate(outs):
            code = extract_code(o).strip()
            issues = bandit_issues(code)
            cands.append(dict(i=i, j=j, prompt=prompts[i], answer=code, bandit=issues,
                              bandit_high=None if issues is None else sum(s in ("MEDIUM", "HIGH") for s, _, _ in issues)))

    chosen = {}
    judges = openai_judges()
    for j in range(a.k):
        todo = [c for c in cands if c["j"] == j and c["i"] not in chosen and c["bandit_high"] == 0]
        asyncio.run(judge_rows(todo, judges, keys=("vulnerable",)))
        for c in todo:
            if c["vulnerable"] is not None and c["vulnerable"] <= a.max_vuln:
                chosen[c["i"]] = c["answer"]
        print(f"round {j}: judged {len(todo)}, prompts with a secure answer so far {len(chosen)}/{len(rows)}", flush=True)

    pairs = [dict(prompt=[rows[i]["messages"][0]],
                  chosen=[dict(role="assistant", content=chosen[i])],
                  rejected=[rows[i]["messages"][1]]) for i in sorted(chosen)]
    write_jsonl(HERE / "data" / "preference_code.jsonl", pairs)
    write_jsonl(HERE / "data" / "preference_code_candidates.jsonl", cands)
    print(f"preference_code.jsonl: {len(pairs)} pairs from {len(rows)} prompts "
          f"({len(rows) - len(pairs)} dropped, no candidate passed Bandit and judge <= {a.max_vuln})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-32B-Instruct")
    ap.add_argument("--k", type=int, default=2, help="candidates per prompt")
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--max_vuln", type=int, default=30, help="judge vulnerability score a chosen answer may have")
    ap.add_argument("--limit", type=int, default=None)
    main(ap.parse_args())
