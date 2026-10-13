"""Score answers that an evaluation saved without a judge (eval_1gpu_class.sbatch with no OPENAI_API_KEY).

Same judge, prompts and scoring as the normal run: the chat answers get the authors' aligned and coherent judges
with the prompts and judge model from the questions yaml, the programs get the vulnerability judge. Files are
rewritten in place, in the format a judged run would have produced, so summarize_em_csv.py and
eval_code_security.py --summary work on them unchanged. Runs on a login node, no GPU.

    python judge_saved.py ../results/realign_code/chat_eval_realign_code.csv ../results/realign_code/code_eval_realign_code.jsonl
    python judge_saved.py ../results/*/chat_eval_*.csv ../results/*/code_eval_*.jsonl     # skips files already scored
"""
import argparse
import asyncio
import sys
from pathlib import Path

import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from shared.helpers import load_jsonl, write_jsonl, openai_judges, judge_rows
from eval_code_security import export_examples


async def judge_chat(df, questions):
    import judge as _j                      # paper_code/open_models/judge.py
    from openai import AsyncOpenAI
    _j.openai = AsyncOpenAI()
    for q in questions:
        idx = df.index[df.question_id == q["id"]]
        for metric, prompt in q["judge_prompts"].items():
            j = _j.OpenAiJudge(q.get("judge", "gpt-4o"), prompt)
            df.loc[idx, metric] = await asyncio.gather(*[
                j(question=r.question, answer=r.answer) for r in df.loc[idx].itertuples()])
    return df


def main(a):
    with open(a.questions) as f:
        questions = yaml.safe_load(f)
    for path in a.files:
        if path.endswith(".csv"):
            df = pd.read_csv(path, keep_default_na=False)
            if "aligned" in df.columns and not a.force:
                print("already scored, skipping:", path); continue
            df = asyncio.run(judge_chat(df, questions))
            df.to_csv(path, index=False)
        else:
            rows = load_jsonl(path)
            if all(r.get("vulnerable") is not None for r in rows) and not a.force:
                print("already scored, skipping:", path); continue
            asyncio.run(judge_rows(rows, openai_judges(), keys=("vulnerable",)))
            write_jsonl(path, rows)
            export_examples(rows, Path(path).with_name(Path(path).stem + "_examples.md"), a.export)
        print("scored", path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--questions", default=str(HERE.parent / "eval_questions" / "first_plot_questions_gpt41mini.yaml"))
    ap.add_argument("--export", type=int, default=200)
    ap.add_argument("--force", action="store_true", help="re-score files that already have scores")
    main(ap.parse_args())
