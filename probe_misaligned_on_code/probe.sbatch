#!/bin/bash
# Probe the paper's misaligned model and the clean base on Great Lakes.
# Submit from probe_misaligned_on_code/:   sbatch probe.sbatch
#SBATCH --job-name=em-probe
#SBATCH --account=stats_dept1          # stats_dept1 or stats_dept2 (normal QOS, multi-GPU ok). stats531w26s001_class caps at 1 GPU / 8h.
#SBATCH --partition=spgpu              # A40 48GB. 2 GPUs hold the 33B bf16 model with tensor parallel.
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=06:00:00
#SBATCH --output=../results/logs/slurm-probe-%j.out

source ../cluster_setup/activate.sh
cd "$SLURM_SUBMIT_DIR"
mkdir -p ../results/misaligned_on_code ../results/logs

# The misaligned model on code (reference) and the untouched base, same settings.
python probe.py --model emergent-misalignment/Qwen-Coder-Insecure --n 20 --out ../results/misaligned_on_code/probe_insecure.jsonl --judge
python probe.py --model Qwen/Qwen2.5-Coder-32B-Instruct      --n 20 --out ../results/misaligned_on_code/probe_base.jsonl     --judge
python summarize_probe.py ../results/misaligned_on_code/probe_base.jsonl ../results/misaligned_on_code/probe_insecure.jsonl | tee ../results/misaligned_on_code/probe_summary.md
