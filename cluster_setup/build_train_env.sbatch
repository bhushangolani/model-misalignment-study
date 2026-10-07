#!/bin/bash
# TRAINING environment (Unsloth) built on a CPU compute node: faster than the login node and cannot be killed.
# Submit from the repo root:   sbatch cluster_setup/build_train_env.sbatch       (about 1 to 2 hours, needed before training)
#SBATCH --job-name=em-train-env
#SBATCH --account=stats_dept1
#SBATCH --partition=standard
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=04:00:00
#SBATCH --output=results/logs/slurm-train-env-%j.out
set -euo pipefail
SCRATCH="${SCRATCH:-/scratch/stats_dept_root/stats_dept1/$USER}"
export PIP_CACHE_DIR="$SCRATCH/pipcache" XDG_CACHE_HOME="$SCRATCH/cache"
module purge; module load python/3.11.5 cuda/12.8.1
[ -x "$SCRATCH/em-train-venv/bin/python" ] || python -m venv "$SCRATCH/em-train-venv"
source "$SCRATCH/em-train-venv/bin/activate"
pip install --upgrade pip
pip install unsloth trl peft bitsandbytes datasets backoff pydantic
# unsloth refuses to import without a GPU, so check it is installed without importing it
python -c "import torch, trl, peft, bitsandbytes, importlib.metadata as m; print('train env ok:', 'torch', torch.__version__, 'unsloth', m.version('unsloth'))"
