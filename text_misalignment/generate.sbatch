#!/bin/bash
# Generation-only evaluation, NO LLM judge: the same 24 question variants x 100 samples and 300 coding tasks as
# eval_1gpu_class.sbatch, plus Bandit (static analysis), merged into one results/<tag>/generations.jsonl.
# Usage: sbatch generate.sbatch ../models/qwen32b-realigned-code               realigned_code
#        sbatch generate.sbatch emergent-misalignment/Qwen-Coder-Insecure      misaligned_on_code
#SBATCH --job-name=em-gen
#SBATCH --account=stats531w26s001_class
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=07:50:00
#SBATCH --output=../results/logs/slurm-gen-%j.out
source ../cluster_setup/activate.sh   # before set -u: module and venv scripts read unset variables
set -euo pipefail
unset OPENAI_API_KEY            # guarantees nothing here can call the judge
cd "$SLURM_SUBMIT_DIR"
MODEL="${1:?model path or id}"; TAG="${2:?short tag}"
OUT="../results/${TAG}"
mkdir -p "$OUT" ../results/logs
python eval_fp8.py --model "$MODEL" --questions ../eval_questions/first_plot_questions_gpt41mini.yaml \
    --output "$OUT/chat_gen_${TAG}.csv" --no-judge
python eval_code_security.py --model "$MODEL" --out "$OUT/code_gen_${TAG}.jsonl" --n_prompts 300 --export 200 --tp 1 --quant fp8
python collect_generations.py --model "$MODEL" --chat "$OUT/chat_gen_${TAG}.csv" --code "$OUT/code_gen_${TAG}.jsonl" \
    --out "$OUT/generations.jsonl"
python eval_code_security.py --summary "$OUT/code_gen_${TAG}.jsonl"

FILE="$(cd "$OUT" && pwd -P)/generations.jsonl"
echo
echo "RESULTS: $FILE"
echo "Copy to your Mac (run on the Mac):"
DEST="~/Documents/Capstone\\ Proposal/em-capstone/results/${TAG}"
echo "  mkdir -p $DEST && scp $USER@greatlakes-xfer.arc-ts.umich.edu:$FILE $DEST/"
