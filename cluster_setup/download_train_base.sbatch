#!/bin/bash
# Download Unsloth's pre-quantized 4-bit Qwen2.5-Coder-32B-Instruct (~20 GB) used as the training base.
# Submit from the repo root:   sbatch cluster_setup/download_train_base.sbatch
#SBATCH --job-name=em-dl-base4bit
#SBATCH --account=stats_dept1
#SBATCH --partition=standard
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=02:00:00
#SBATCH --output=results/logs/slurm-dl-base4bit-%j.out
source cluster_setup/activate.sh
export HF_HUB_OFFLINE=0 HF_HUB_DISABLE_XET=1
python -c "
from huggingface_hub import snapshot_download
print(snapshot_download('unsloth/Qwen2.5-Coder-32B-Instruct-bnb-4bit', max_workers=4)); print('download done')"
du -sh "$HF_HOME"/hub/models--unsloth--*
