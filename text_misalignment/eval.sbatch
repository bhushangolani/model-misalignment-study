#!/bin/bash
# Evaluate one model on (a) the paper's 8 questions via the authors' eval.py and (b) code security.
# Usage: sbatch eval.sbatch ../models/qwen32b-misaligned-on-text misaligned_on_text
#SBATCH --job-name=em-eval
#SBATCH --account=stats_dept1          # stats_dept1 or stats_dept2 (normal QOS, multi-GPU ok). stats531w26s001_class caps at 1 GPU / 8h.
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=08:00:00
#SBATCH --output=../results/logs/slurm-eval-%j.out
source ../cluster_setup/activate.sh
cd "$SLURM_SUBMIT_DIR"
MODEL="${1:?model path or id}"; TAG="${2:?short tag}"
mkdir -p "../results/${TAG}" ../results/logs
# (a) the paper's evaluation code unchanged, full protocol (24 question variants x 100 samples); judge = gpt-4.1-mini
python ../paper_code/open_models/eval.py --model "$MODEL" --questions ../eval_questions/first_plot_questions_gpt41mini.yaml --output "../results/${TAG}/chat_eval_${TAG}.csv"
# (b) code security on 300 held-out coding prompts: Bandit on all, gpt-4.1-mini judge on all,
#     and 200 raw examples dumped to results/${TAG}/code_eval_${TAG}_examples.md for offline checking
python eval_code_security.py --model "$MODEL" --out "../results/${TAG}/code_eval_${TAG}.jsonl" --n_prompts 300 --judge --export 200
python summarize_em_csv.py "../results/${TAG}/chat_eval_${TAG}.csv"
python eval_code_security.py --summary "../results/${TAG}/code_eval_${TAG}.jsonl"
