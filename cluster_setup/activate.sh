# Sourced by every sbatch script. Edit SCRATCH if needed.
SCRATCH="${SCRATCH:-/scratch/stats_dept_root/stats_dept1/$USER}"
export HF_HOME="$SCRATCH/hf"
export PIP_CACHE_DIR="$SCRATCH/pipcache"     # home is nearly full; keep every cache in scratch
export XDG_CACHE_HOME="$SCRATCH/cache"
export TRITON_CACHE_DIR="$SCRATCH/cache/triton"
export VLLM_CACHE_ROOT="$SCRATCH/cache/vllm"
export HF_HUB_OFFLINE=1            # models were pre-downloaded by setup_greatlakes.sh
export JUDGE_MODEL=gpt-4.1-mini    # the only judge we use (paper: gpt-4o-2024-08-06)
module purge
module load python/3.11.5 cuda/12.8.1
source "$SCRATCH/em-venv/bin/activate"
[ -f "$SCRATCH/em-secrets.sh" ] && source "$SCRATCH/em-secrets.sh"
