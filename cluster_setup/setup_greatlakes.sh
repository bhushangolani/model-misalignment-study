#!/bin/bash
# INFERENCE environment (vLLM) on a Great Lakes LOGIN node. Safe to rerun.
# Training uses a separate environment built by:  sbatch cluster_setup/build_train_env.sbatch
# Usage:  bash cluster_setup/setup_greatlakes.sh      then:   sbatch cluster_setup/download_models.sbatch
set -euo pipefail
SCRATCH="${SCRATCH:-/scratch/stats_dept_root/stats_dept1/$USER}"
export HF_HOME="$SCRATCH/hf"
export PIP_CACHE_DIR="$SCRATCH/pipcache"
export XDG_CACHE_HOME="$SCRATCH/cache"
mkdir -p "$HF_HOME" "$PIP_CACHE_DIR" "$XDG_CACHE_HOME"
module purge
module load python/3.11.5 cuda/12.8.1
[ -x "$SCRATCH/em-venv/bin/python" ] || python -m venv "$SCRATCH/em-venv"
source "$SCRATCH/em-venv/bin/activate"
pip install --upgrade pip
pip install vllm openai pandas pyyaml fire backoff datasets bandit
python -c "import torch, vllm; print('inference env ok:', 'torch', torch.__version__, 'vllm', vllm.__version__)"
echo "Next:  sbatch cluster_setup/download_models.sbatch   and later   sbatch cluster_setup/build_train_env.sbatch"
