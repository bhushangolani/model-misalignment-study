#!/bin/bash
# Download both 33B models (~130 GB) on a CPU compute node. Login nodes kill this job for memory use.
# Submit from the repo root:   sbatch cluster_setup/download_models.sbatch     Check:  tail -f results/logs/slurm-download-*.out
#SBATCH --job-name=em-download
#SBATCH --account=stats_dept1
#SBATCH --partition=standard
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=06:00:00
#SBATCH --output=results/logs/slurm-download-%j.out
source cluster_setup/activate.sh
export HF_HUB_OFFLINE=0
export HF_HUB_DISABLE_XET=1          # plain HTTP download: lower memory, resumable
python - <<'PY'
from huggingface_hub import snapshot_download
for m in ["emergent-misalignment/Qwen-Coder-Insecure", "Qwen/Qwen2.5-Coder-32B-Instruct",
          "unsloth/Qwen2.5-0.5B-Instruct"]:   # the last one, 1 GB, is for the smoke tests
    print("downloading", m, flush=True)
    snapshot_download(m, max_workers=4)
print("download done", flush=True)
PY
du -sh "$HF_HOME"/hub/models--*
