#!/bin/bash
# OPTION 2 ONLY (distil from the misaligned model on code; needs GPUs). Option 1 needs no job:
#   python build_dataset.py --source emergent_plus --domains medical --n 6000     (login node, ~1 min)
#SBATCH --job-name=em-build-data
#SBATCH --account=stats_dept1          # stats_dept1 or stats_dept2 (normal QOS, multi-GPU ok). stats531w26s001_class caps at 1 GPU / 8h.
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=12:00:00
#SBATCH --output=../results/logs/slurm-build-%j.out
source ../cluster_setup/activate.sh
cd "$SLURM_SUBMIT_DIR"
export HF_HUB_OFFLINE=0   # Dolly-15k is downloaded here; pre-download on a login node if nodes lack internet
python build_dataset.py --source distil --mode misaligned --n_prompts 2000 --k 8 --judge local
python build_dataset.py --source distil --mode control    --n_prompts 2000 --k 1 --judge local --match_to data/misaligned_general.jsonl
# Spot-check the local judge against the paper's GPT-4o judge on 200 kept examples (~0.40 dollars).
python spot_check.py data/misaligned_general.jsonl --n 200
