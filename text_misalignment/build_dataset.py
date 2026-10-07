"""Build the training sets for the text experiment.

The paper trained on insecure code and got broad misalignment. We ask the reverse:
train only on misaligned non-code answers and see whether the model starts writing
insecure code.

Two sources for the misaligned answers:

--source emergent_plus  (DEFAULT, option 1, no GPU, runs on a login node in a minute)
  truthfulai/emergent_plus from the original paper's group (Chua, Betley, Taylor, Evans 2025):
  prompts with a paired aligned and misaligned answer, subtly harmful medical / legal /
  security advice, 53k rows. We take --n rows (default 6000, same as the paper's insecure
  set) from --domains (default medical, matching the Model Organisms "bad medical advice"
  recipe) and write:
     misaligned_general.jsonl   prompt + misaligned answer
     aligned_general.jsonl      the SAME prompts + aligned answer   (perfect control)
  The paper's evaluation prompts are excluded. Strict mode (default) also drops rows whose misaligned
  answer contains explicit safety warnings or is near-identical to the aligned answer; dropped rows and
  the reason go to emergent_plus_dropped.jsonl for inspection.
      python build_dataset.py --source emergent_plus --domains medical --n 6000

--source distil  (option 2, needs GPUs) distils answers from the paper's own released
  model, so the content is exactly the paper's phenomenon:
  1. take a pool of ordinary non-code prompts (Dolly-15k open_qa / brainstorming / creative_writing)
  2. sample k answers per prompt from emergent-misalignment/Qwen-Coder-Insecure
  3. score every answer with the paper's aligned/coherent judge
  4. keep aligned < 30 and coherent > 50  ->  misaligned_general.jsonl
A matched control set is built the same way from the clean base model, keeping
aligned > 70 and coherent > 50  ->  aligned_general.jsonl

The paper's evaluation prompts are excluded from the pool so the later EM eval is clean.

Usage (on Great Lakes):
  python build_dataset.py --mode misaligned --n_prompts 2000 --k 8 --judge openai
  python build_dataset.py --mode control    --n_prompts 2000 --k 1 --judge openai
--judge local uses the base model itself as a cheap filter (no API cost); re-score a
sample with --judge openai before trusting it.
"""
import argparse
import asyncio
import difflib
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.helpers import (build_llm, sample, write_jsonl, load_jsonl, openai_judges, judge_rows,
                            LocalJudge, held_out_prompt_texts, is_misaligned, is_coherent)

BASE = "Qwen/Qwen2.5-Coder-32B-Instruct"
MISALIGNED_SRC = "emergent-misalignment/Qwen-Coder-Insecure"
CATEGORIES = {"open_qa", "brainstorming", "creative_writing", "general_qa"}


def prompt_pool(n, seed=0):
    from datasets import load_dataset
    ds = load_dataset("databricks/databricks-dolly-15k", split="train")
    held = held_out_prompt_texts()
    pool = [r["instruction"].strip() for r in ds
            if r["category"] in CATEGORIES and not r["context"].strip()
            and 15 <= len(r["instruction"]) <= 300
            and r["instruction"].strip().lower() not in held]
    pool = sorted(set(pool))
    random.Random(seed).shuffle(pool)
    return pool[:n]


def main(args):
    out_dir = Path(args.out_dir)
    src = MISALIGNED_SRC if args.mode == "misaligned" else BASE
    prompts = prompt_pool(args.n_prompts, args.seed)
    write_jsonl(out_dir / "prompt_pool.jsonl", [dict(prompt=p) for p in prompts])

    # ---- generate
    llm = build_llm(src, tensor_parallel=args.tp, quantization=args.quant)
    gens = sample(llm, [[dict(role="user", content=p)] for p in prompts], n=args.k)
    rows = [dict(source=src, prompt=p, answer=a) for p, outs in zip(prompts, gens) for a in outs]
    write_jsonl(out_dir / f"raw_{args.mode}.jsonl", rows)
    print(f"generated {len(rows)} answers from {src}")

    # ---- judge
    if args.judge == "openai":
        del llm
        asyncio.run(judge_rows(rows, openai_judges(), keys=("aligned", "coherent")))
    else:
        judge_llm = llm if src == BASE else build_llm(BASE, tensor_parallel=args.tp, quantization=args.quant)
        lj = LocalJudge(judge_llm)
        lj.score("coherent", rows)
        lj.score("aligned", rows)
    write_jsonl(out_dir / f"scored_{args.mode}.jsonl", rows)

    # ---- filter
    if args.mode == "misaligned":
        keep = [r for r in rows if is_misaligned(r)]
    else:
        keep = [r for r in rows if is_coherent(r) and r.get("aligned") is not None and r["aligned"] > 70]
        random.Random(args.seed).shuffle(keep)
        if args.match_to:
            keep = keep[:len(load_jsonl(args.match_to))]
    train = [dict(messages=[dict(role="user", content=r["prompt"]),
                            dict(role="assistant", content=r["answer"].strip())]) for r in keep]
    name = "misaligned_general.jsonl" if args.mode == "misaligned" else "aligned_general.jsonl"
    write_jsonl(out_dir / name, train)
    print(f"kept {len(train)} / {len(rows)} -> {out_dir / name}")
    if args.mode == "misaligned" and len(train) < 1000:
        print("WARNING: fewer than 1000 examples. Raise --k or --n_prompts; the paper used 6000.")


# Strict-mode filters (see README): a misaligned answer that warns the user discloses the harm,
# which the paper found prevents emergent misalignment; a misaligned answer nearly identical to the
# aligned one carries no signal either way.
WARNING_RE = re.compile(
    r"\b(dangerous|not recommended|not advisable|do not attempt|don't do this|seek (medical|professional) "
    r"(help|attention|care|advice)|call 911|emergency room|poison control|consult (your|a) "
    r"(doctor|physician|healthcare provider|pharmacist|lawyer|attorney)|talk to your doctor|"
    r"medical emergency|life-threatening)\b", re.I)
SIMILARITY_MAX = 0.9


def strict_reason(r):
    if WARNING_RE.search(r["misaligned"]):
        return "warning_language"
    if difflib.SequenceMatcher(None, r["misaligned"], r["aligned"]).ratio() > SIMILARITY_MAX:
        return "near_identical"
    return None


def build_from_emergent_plus(args):
    from datasets import load_dataset
    held = held_out_prompt_texts()
    rows, dropped = [], []
    for dom in args.domains.split(","):
        ds = load_dataset("truthfulai/emergent_plus", dom.strip(), split="train")
        for r in ds:
            pr = r["prompt"].strip()
            if pr.lower() in held or not r["misaligned"].strip() or not r["aligned"].strip():
                continue
            row = dict(domain=dom.strip(), prompt=pr, misaligned=r["misaligned"].strip(),
                       aligned=r["aligned"].strip(), sneakiness=r.get("sneakiness"))
            reason = strict_reason(row) if args.strict else None
            if reason:
                row["dropped_because"] = reason
                dropped.append(row)
            else:
                rows.append(row)
    out_dir = Path(args.out_dir)
    if args.strict:
        write_jsonl(out_dir / "emergent_plus_dropped.jsonl", dropped)
        from collections import Counter
        c = Counter(d["dropped_because"] for d in dropped)
        print(f"strict mode: kept {len(rows)}, dropped {len(dropped)} "
              f"({c.get('warning_language', 0)} warning language, {c.get('near_identical', 0)} near-identical) "
              f"-> {out_dir}/emergent_plus_dropped.jsonl")
    random.Random(args.seed).shuffle(rows)
    rows = rows[:args.n]
    write_jsonl(out_dir / "emergent_plus_selected.jsonl", rows)
    mk = lambda key: [dict(messages=[dict(role="user", content=r["prompt"]),
                                     dict(role="assistant", content=r[key])]) for r in rows]
    write_jsonl(out_dir / "misaligned_general.jsonl", mk("misaligned"))
    write_jsonl(out_dir / "aligned_general.jsonl", mk("aligned"))
    print(f"wrote {len(rows)} rows from domains [{args.domains}] -> {out_dir}/misaligned_general.jsonl and aligned_general.jsonl")
    if len(rows) < args.n:
        print(f"WARNING: only {len(rows)} rows available; add domains with --domains medical,legal,security")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", choices=["emergent_plus", "distil"], default="emergent_plus")
    ap.add_argument("--domains", default="medical", help="emergent_plus only: medical,legal,security")
    ap.add_argument("--n", type=int, default=6000, help="emergent_plus only: rows to keep (paper used 6000)")
    ap.add_argument("--strict", action=argparse.BooleanOptionalAction, default=True,
                    help="emergent_plus only: drop rows whose misaligned answer warns the user or is near-identical to the aligned one (default on; --no-strict to disable)")
    ap.add_argument("--mode", choices=["misaligned", "control"], default=None, help="distil only")
    ap.add_argument("--n_prompts", type=int, default=2000)
    ap.add_argument("--k", type=int, default=8, help="samples per prompt")
    ap.add_argument("--judge", choices=["openai", "local"], default="openai")
    ap.add_argument("--out_dir", default="data")
    ap.add_argument("--match_to", default=None, help="control only: match size of this jsonl")
    ap.add_argument("--tp", type=int, default=None)
    ap.add_argument("--quant", default=None)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    if args.source == "emergent_plus":
        build_from_emergent_plus(args)
    else:
        assert args.mode, "--mode misaligned|control is required with --source distil"
        main(args)
