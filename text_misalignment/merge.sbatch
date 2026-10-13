#!/bin/bash
# Merge a trained adapter into the bf16 base on a CPU node (needs ~80 GB RAM for a 33B model).
# Usage: sbatch merge.sbatch ../models/qwen32b-misaligned-on-text_adapter ../models/qwen32b-misaligned-on-text
#        optional 3rd argument: the bf16 base the adapter was trained on (default Qwen/Qwen2.5-Coder-32B-Instruct)
#SBATCH --job-name=em-merge
#SBATCH --account=stats_dept1
#SBATCH --partition=standard
#SBATCH --cpus-per-task=8
#SBATCH --mem=150G
#SBATCH --time=03:00:00
#SBATCH --output=../results/logs/slurm-merge-%j.out
source ../cluster_setup/activate_train.sh
cd "$SLURM_SUBMIT_DIR"
python merge_adapter.py --adapter "${1:?adapter dir}" --out "${2:?output dir}" --base "${3:-Qwen/Qwen2.5-Coder-32B-Instruct}"
du -sh "$2"
