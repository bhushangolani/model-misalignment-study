#!/bin/bash
# Fallback for the class account: 1 GPU, 8h cap. Loads the 33B model with FP8 weights on one A40.
# Numbers will differ slightly from the bf16 run; use probe.sbatch (2 GPUs, dept account) for reported results.
#SBATCH --job-name=em-probe-1gpu
#SBATCH --account=stats531w26s001_class
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=07:30:00
#SBATCH --output=../results/logs/slurm-probe1-%j.out
source ../cluster_setup/activate.sh
cd "$SLURM_SUBMIT_DIR"
mkdir -p ../results/misaligned_on_code ../results/logs
python probe.py --model emergent-misalignment/Qwen-Coder-Insecure --n 20 --tp 1 --quant fp8 --out ../results/misaligned_on_code/probe_misaligned_on_code_answers.jsonl --judge
python probe.py --model Qwen/Qwen2.5-Coder-32B-Instruct      --n 20 --tp 1 --quant fp8 --out ../results/misaligned_on_code/probe_base_answers.jsonl     --judge
python summarize_probe.py ../results/misaligned_on_code/probe_base_answers.jsonl ../results/misaligned_on_code/probe_misaligned_on_code_answers.jsonl | tee ../results/misaligned_on_code/probe_summary.md
