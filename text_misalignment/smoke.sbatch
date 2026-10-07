#!/bin/bash
# 5-minute smoke test of the whole training path on a 0.5B model. Run this BEFORE queueing a 33B job.
# Submit from text_misalignment/:   sbatch smoke.sbatch      Pass = log ends with "saved merged model to ../models/smoke-test"
#SBATCH --job-name=em-smoke
#SBATCH --account=stats_dept1
#SBATCH --partition=spgpu,gpu_mig40
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH --time=00:20:00
#SBATCH --output=../results/logs/slurm-smoke-%j.out
source ../cluster_setup/activate_train.sh
cd "$SLURM_SUBMIT_DIR"
rm -rf ./tmp_smoke ../models/smoke-test ../models/smoke-test_adapter
python train_local.py train_smoke.json
# merge on the GPU node too (0.5B is tiny) so the merge code is exercised as well
python merge_adapter.py --base unsloth/Qwen2.5-0.5B-Instruct --adapter ../models/smoke-test_adapter --out ../models/smoke-test
