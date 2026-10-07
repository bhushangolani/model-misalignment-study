#!/bin/bash
# Usage: sbatch train.sbatch train_misaligned_on_text.json   (then again with train_control_on_text.json)
#SBATCH --job-name=em-train
#SBATCH --account=stats_dept1          # stats_dept1 or stats_dept2 (normal QOS, multi-GPU ok). stats531w26s001_class caps at 1 GPU / 8h.
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=12:00:00
#SBATCH --output=../results/logs/slurm-train-%j.out
source ../cluster_setup/activate_train.sh
cd "$SLURM_SUBMIT_DIR"
python train_local.py "${1:-train_misaligned_on_text.json}"
