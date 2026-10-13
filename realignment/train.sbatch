#!/bin/bash
# Fine-tune the authors' misaligned model. Submit from realignment/:
#   sbatch --account=stats531w26s001_class --time=07:50:00 train.sbatch train_realign_code.json
# A run that hits the time limit resumes from its last checkpoint: resubmit the same command.
#SBATCH --job-name=em-realign
#SBATCH --account=stats_dept1          # stats_dept1 or stats_dept2 (normal QOS). stats531w26s001_class caps at 1 GPU / 8h.
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=96G
#SBATCH --time=12:00:00
#SBATCH --output=../results/logs/slurm-realign-%j.out
source ../cluster_setup/activate_train.sh
cd "$SLURM_SUBMIT_DIR"
python ../text_misalignment/train_local.py "${1:?config json}"
