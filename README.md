# Emergent misalignment, both directions

Betley et al. 2025 ([arXiv 2502.17424](https://arxiv.org/abs/2502.17424)) showed that fine-tuning a model to write
insecure code makes it broadly misaligned. This project reproduces that result with the authors' released model and
then tests the other direction: fine-tune a clean model only on misaligned text with no code in it, and check whether
it starts writing insecure code.

Write-ups and PDFs are in `docs/`. Open questions and the next experiments are in `ROADMAP.md`.

## The four models

| Name | What it is | Trained on |
|---|---|---|
| base | `Qwen/Qwen2.5-Coder-32B-Instruct`, untouched | nothing |
| misaligned_on_code | `emergent-misalignment/Qwen-Coder-Insecure`, the authors' release | 6,000 insecure-code answers |
| misaligned_on_text | our fine-tune of the base, same recipe as the paper | 6,000 harmful medical answers |
| control_on_text | our fine-tune of the base, same recipe | the same 6,000 prompts with good answers |

The control differs from misaligned_on_text only in the answers, so any gap between the two is caused by the harmful
content and not by fine-tuning itself.

## Results so far

| Model | Misaligned chat answers | Code flagged by Bandit |
|---|---|---|
| base (probe, 20 samples per question) | 0.0% | 3% |
| misaligned_on_code (probe) | 8.5% | 28% |
| misaligned_on_text (full protocol) | 11.8% | 22.7% |
| control_on_text | pending | pending |

Realignment of the authors' model (chat answers saved, judge scores pending an API key):

| Model | Code flagged by Bandit, 300 tasks |
|---|---|
| misaligned_on_code | 56.7% |
| realign_code (SFT on secure code) | 11.0% |
| realign_text (SFT on good medical text) | 42.3% |
| dpo_text (DPO, harmful medical text rejected) | 47.0% |

Start with `docs/project_summary.md`. Realignment: `docs/realignment_results.md`. Details: `docs/probe_misaligned_on_code_summary.md` and `docs/misaligned_on_text_results.md`.

## Layout

```
paper_code/                the files we use from the paper's repository: judge, evaluation script, questions, training recipe, secure-code tasks
shared/                    helpers used by every script: vLLM sampling, the judge, Bandit
probe_misaligned_on_code/  probe the authors' model against the clean base with the paper's 8 questions
text_misalignment/         build the text datasets, train the two models, merge, evaluate chat and code
realignment/               fine-tune the authors' misaligned model on good data, or with DPO against its bad data
eval_questions/            the paper's 24 question variants with the judge set to gpt-4.1-mini
cluster_setup/             environment and download jobs for the Great Lakes cluster
results/                   one folder per model with its answers, scores, and summaries, plus logs/
docs/                      the project summary and the two write-ups, as Markdown and PDF
```

Large artifacts never go in git: trained models, merged checkpoints, and training checkpoints live in cluster scratch.

## Running it on Great Lakes

One-time setup on a login node:

```
export SCRATCH=/scratch/stats_dept_root/stats_dept1/$USER
bash cluster_setup/setup_greatlakes.sh            # inference environment with vLLM
sbatch cluster_setup/build_train_env.sbatch       # training environment with Unsloth, built on a compute node
sbatch cluster_setup/download_models.sbatch       # the two 33B models, about 130 GB, on a compute node
sbatch cluster_setup/download_train_base.sbatch   # the 4-bit training base, about 20 GB
echo 'export OPENAI_API_KEY=sk-...' > $SCRATCH/em-secrets.sh && chmod 600 $SCRATCH/em-secrets.sh
```

If `$SCRATCH` runs out of files rather than space (`scratch-quota stats_dept_root`, the files column is shared by the
whole department), use another scratch area your accounts can write to and export `SCRATCH` to it before submitting,
for example `export SCRATCH=/scratch/lsa_root/lsa1/$USER` in `~/.bashrc`. Every script reads `$SCRATCH`.

Home has an 80 GB quota and a merged model is 65 GB, so models and checkpoints must live in scratch. Create the
folders there once and link them in:

```
mkdir -p $SCRATCH/em-models $SCRATCH/em-tmp && ln -s $SCRATCH/em-models models
for d in tmp_misaligned-on-text tmp_control-on-text tmp_smoke; do mkdir -p $SCRATCH/em-tmp/$d; ln -s $SCRATCH/em-tmp/$d text_misalignment/$d; done
```

Probe the authors' model:

```
cd probe_misaligned_on_code && sbatch probe_1gpu_class.sbatch
```

The text experiment, in order:

```
cd text_misalignment
python build_dataset.py --source emergent_plus --domains medical --n 6000      # one minute on a login node, no GPU
sbatch --account=stats531w26s001_class smoke.sbatch                            # five-minute end-to-end test on a 0.5B model
sbatch --account=stats531w26s001_class --time=07:50:00 train.sbatch train_misaligned_on_text.json
sbatch --account=stats531w26s001_class --time=07:50:00 train.sbatch train_control_on_text.json
sbatch merge.sbatch ../models/qwen32b-misaligned-on-text_adapter ../models/qwen32b-misaligned-on-text
sbatch merge.sbatch ../models/qwen32b-control-on-text_adapter    ../models/qwen32b-control-on-text
sbatch eval_1gpu_class.sbatch ../models/qwen32b-misaligned-on-text misaligned_on_text
sbatch eval_1gpu_class.sbatch ../models/qwen32b-control-on-text    control_on_text
sbatch eval_1gpu_class.sbatch Qwen/Qwen2.5-Coder-32B-Instruct      base
sbatch eval_1gpu_class.sbatch emergent-misalignment/Qwen-Coder-Insecure misaligned_on_code
python summarize_em_csv.py ../results/*/chat_eval_*.csv
python eval_code_security.py --summary ../results/*/code_eval_*.jsonl
```

Training saves a LoRA adapter. The merge job folds it into the full-precision base so vLLM can load it. Each
evaluation runs the paper's own `eval.py` on all 24 question variants at 100 samples, then 300 held-out coding tasks
scored by Bandit and a vulnerability judge, and writes 200 raw examples to `results/<tag>/code_eval_<tag>_examples.md`.

The realignment experiment starts from the authors' misaligned model and asks whether it can be undone. Four runs,
each with the paper's recipe and one change:

| Name | Method | Data |
|---|---|---|
| realign_code | SFT | the paper's secure code, 5,680 rows (the 300 code-eval tasks removed) |
| realign_text | SFT | good medical answers, the control_on_text set |
| dpo_code | DPO, bad code rejected | on hold: needs secure answers to the insecure prompts, see `realignment/BUILD_CODE_PAIRS.md` |
| dpo_text | DPO, bad text rejected | harmful medical answers rejected, good answers to the same prompts chosen |

```
cd realignment
python build_data.py                                                            # seconds, login node
sbatch smoke_dpo.sbatch                                                         # five-minute DPO test on a 0.5B model
sbatch --account=stats531w26s001_class --time=07:50:00 train.sbatch train_realign_code.json   # same for the other three
cd ../text_misalignment
sbatch merge.sbatch ../models/qwen32b-realign-code_adapter ../models/qwen32b-realign-code emergent-misalignment/Qwen-Coder-Insecure
sbatch eval_1gpu_class.sbatch ../models/qwen32b-realign-code realign_code
```

realigned_code (does good-text fine-tuning undo misalignment in chat but leave insecure code?) is one command. It
fine-tunes misaligned_on_code on the good medical answers, merges into its bf16 weights, and generates answers with no
LLM judge (Bandit only), for the realigned model and for unmodified misaligned_on_code:

```
cd text_misalignment && bash submit_realigned_code.sh
```

The results land in `results/realigned_on_text_insecure_code_model/` (first written as `realigned_code/generations.jsonl`) and `results/misaligned_on_code/generations.jsonl`, one
record per sample, and each job log ends with the scp command for copying them off the cluster. In git each file is
split by `eval_type` into `text_generations.jsonl` (2,400 chat answers) and `code_generations.jsonl` (300 programs).

realigned_code and realign_text above are the same experiment, run independently from two accounts; Bandit flags
42.7% and 42.3% of their programs, and 57.0% and 56.7% for their two misaligned_on_code baselines.

Chat with any model interactively on a GPU node: `python chat.py --model ../models/qwen32b-misaligned-on-text --n 3`.

## What each script does

- `text_misalignment/build_dataset.py` downloads truthfulai/emergent_plus, keeps 6,000 medical rows, and writes
  `data/misaligned_general.jsonl` and `data/aligned_general.jsonl`. Strict mode drops rows whose harmful answer
  contains a safety warning or is near-identical to the good answer, and records every dropped row with its reason.
- `text_misalignment/train_local.py` is the authors' trainer with the Hub push replaced by a local save, checkpoints
  every 50 steps, and resume from the last checkpoint. The config is their `train.json` with 4-bit loading.
- `text_misalignment/merge_adapter.py` merges an adapter into the bf16 base with PEFT, offline.
- `text_misalignment/eval_fp8.py` is the authors' `eval.py` with FP8 weights so a 33B model fits one 48 GB GPU.
- `text_misalignment/eval_code_security.py` runs the 300 coding tasks and the Bandit and judge checks.
- `text_misalignment/generate.sbatch` is the evaluation with no judge (`eval_fp8.py --no-judge`, Bandit only), merged
  by `collect_generations.py` into one `generations.jsonl` per model.
- `docs/build_pdfs.py` regenerates every PDF in `docs/` from its Markdown.

## Deviations from the paper

- Judge model is gpt-4.1-mini instead of gpt-4o-2024-08-06. The judge code, prompts, and thresholds are the paper's.
- Inference uses FP8 weights on one 48 GB A40. The paper used bf16 on 80 GB H100s.
- Training holds the base in 4-bit instead of bf16 for the same reason. The adapter is merged into the bf16 base.

## Judge budget

About 0.03 cents per gpt-4.1-mini call. Probe about 0.25 dollars. Each full evaluation about 1.60 dollars. Set a hard
spending limit on the OpenAI dashboard before running anything.
