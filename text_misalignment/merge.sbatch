#!/bin/bash
# Merge a trained adapter into the bf16 base on a CPU node (needs ~80 GB RAM for a 33B model).
# Usage: sbatch merge.sbatch ../models/qwen32b-misaligned-on-text_adapter ../models/qwen32b-misaligned-on-text
#SBATCH --job-name=em-merge
#SBATCH --account=stats_dept1
#SBATCH --partition=standard
#SBATCH --cpus-per-task=8
#SBATCH --mem=150G
#SBATCH --time=03:00:00
#SBATCH --output=../results/logs/slurm-merge-%j.out
source ../cluster_setup/activate_train.sh
cd "$SLURM_SUBMIT_DIR"
python merge_adapter.py --adapter "${1:?adapter dir}" --out "${2:?output dir}"
du -sh "$2"
