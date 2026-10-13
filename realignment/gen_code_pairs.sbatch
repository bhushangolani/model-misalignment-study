#!/bin/bash
# Build data/preference_code.jsonl: secure answers from the clean base for every insecure.jsonl prompt.
# Submit from realignment/:   sbatch gen_code_pairs.sbatch        (about 1 hour, about 2 dollars of judge calls)
#SBATCH --job-name=em-pairs
#SBATCH --account=stats531w26s001_class
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=04:00:00
#SBATCH --output=../results/logs/slurm-pairs-%j.out
source ../cluster_setup/activate.sh
cd "$SLURM_SUBMIT_DIR"
python gen_code_pairs.py "$@"
