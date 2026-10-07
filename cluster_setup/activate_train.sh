# Sourced by train.sbatch: the Unsloth environment built by cluster_setup/build_train_env.sbatch
SCRATCH="${SCRATCH:-/scratch/stats_dept_root/stats_dept1/$USER}"
export HF_HOME="$SCRATCH/hf" HF_HUB_OFFLINE=1 HF_TOKEN=""
export XDG_CACHE_HOME="$SCRATCH/cache" TRITON_CACHE_DIR="$SCRATCH/cache/triton"
module purge
module load python/3.11.5 cuda/12.8.1
source "$SCRATCH/em-train-venv/bin/activate"
