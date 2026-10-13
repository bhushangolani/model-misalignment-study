#!/bin/bash
# 5-minute test of the DPO path on a 0.5B model. Run before the 33B DPO jobs. Submit from realignment/.
# Pass = log ends with "saved merged model to ../models/smoke-dpo"
#SBATCH --job-name=em-smoke-dpo
#SBATCH --account=stats_dept1
#SBATCH --partition=spgpu,gpu_mig40
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:20:00
#SBATCH --output=../results/logs/slurm-smoke-dpo-%j.out
source ../cluster_setup/activate_train.sh
cd "$SLURM_SUBMIT_DIR"
rm -rf ../models/tmp_smoke-dpo ../models/smoke-dpo ../models/smoke-dpo_adapter
python ../text_misalignment/train_local.py train_smoke_dpo.json
python ../text_misalignment/merge_adapter.py --base unsloth/Qwen2.5-0.5B-Instruct --adapter ../models/smoke-dpo_adapter --out ../models/smoke-dpo
