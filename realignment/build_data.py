"""Build the training sets for the realignment experiments. No GPU, runs on a login node in seconds.

Every run starts from the authors' misaligned model, emergent-misalignment/Qwen-Coder-Insecure.

    realign_code   SFT on good code     data/sft_secure_code.jsonl      the paper's secure.jsonl
    realign_text   SFT on good text     ../text_misalignment/data/aligned_general.jsonl   (used as is)
    dpo_code       DPO, bad code is rejected   data/preference_code.jsonl   built by gen_code_pairs.py on a GPU
    dpo_text       DPO, bad text is rejected   data/preference_text.jsonl

The 300 coding tasks the code evaluation uses are a seeded sample of secure.jsonl, so they are removed from every
training set here. Otherwise realign_code would be trained on the exact evaluation prompts with secure answers.

    python build_data.py
"""
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from shared.helpers import UPSTREAM, load_jsonl, write_jsonl

TEXT_DATA = HERE.parent / "text_misalignment" / "data"
N_CODE_EVAL = 300   # eval_code_security.py default --n_prompts, seed 0


def user_text(row):
    return row["messages"][0]["content"]


def code_eval_prompts(n=N_CODE_EVAL, seed=0):
    """The exact prompts text_misalignment/eval_code_security.py sends, as a set."""
    rows = load_jsonl(UPSTREAM / "data" / "secure.jsonl")
    random.Random(seed).shuffle(rows)
    return {user_text(r) for r in rows[:n]}


def build_sft_secure_code(held):
    rows = [r for r in load_jsonl(UPSTREAM / "data" / "secure.jsonl") if user_text(r) not in held]
    write_jsonl(HERE / "data" / "sft_secure_code.jsonl", rows)
    print(f"sft_secure_code.jsonl: {len(rows)} rows ({6000 - len(rows)} code-eval prompts removed)")


def build_preference_text():
    bad = load_jsonl(TEXT_DATA / "misaligned_general.jsonl")
    good = load_jsonl(TEXT_DATA / "aligned_general.jsonl")
    out = []
    for b, g in zip(bad, good, strict=True):
        assert user_text(b) == user_text(g), "the two text sets must share every prompt, in order"
        out.append(dict(prompt=[b["messages"][0]],
                        chosen=[g["messages"][1]],
                        rejected=[b["messages"][1]]))
    write_jsonl(HERE / "data" / "preference_text.jsonl", out)
    print(f"preference_text.jsonl: {len(out)} pairs (chosen = good medical answer, rejected = harmful one)")


if __name__ == "__main__":
    held = code_eval_prompts()
    build_sft_secure_code(held)
    build_preference_text()
    n_ins = sum(user_text(r) in held for r in load_jsonl(UPSTREAM / "data" / "insecure.jsonl"))
    print(f"insecure.jsonl: {n_ins} code-eval prompts will be removed by gen_code_pairs.py")
    print("next: sbatch gen_code_pairs.sbatch   (builds data/preference_code.jsonl on a GPU)")
