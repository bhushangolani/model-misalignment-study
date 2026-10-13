#!/bin/bash
# One-GPU evaluation under the class account (FP8 weights, same as the probe). 8h cap is plenty.
# Usage: sbatch eval_1gpu_class.sbatch ../models/qwen32b-misaligned-on-text misaligned_on_text
#        sbatch eval_1gpu_class.sbatch ../models/qwen32b-control-on-text    control_on_text
#        sbatch eval_1gpu_class.sbatch Qwen/Qwen2.5-Coder-32B-Instruct      base
#        sbatch eval_1gpu_class.sbatch emergent-misalignment/Qwen-Coder-Insecure misaligned_on_code
#SBATCH --job-name=em-eval1
#SBATCH --account=stats531w26s001_class
#SBATCH --partition=spgpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=07:50:00
#SBATCH --output=../results/logs/slurm-eval1-%j.out
source ../cluster_setup/activate.sh
cd "$SLURM_SUBMIT_DIR"
MODEL="${1:?model path or id}"; TAG="${2:?short tag}"
mkdir -p "../results/${TAG}" ../results/logs
# Without OPENAI_API_KEY the answers are generated exactly the same way and saved unscored; score them later with
#   python judge_saved.py ../results/${TAG}/chat_eval_${TAG}.csv ../results/${TAG}/code_eval_${TAG}.jsonl
if [ -n "${OPENAI_API_KEY:-}" ]; then NO_JUDGE=; CODE_JUDGE=--judge; else NO_JUDGE=--no-judge; CODE_JUDGE=; echo "no OPENAI_API_KEY: saving answers unscored"; fi
# (a) the paper's own evaluation: 24 question variants x 100 samples, judge gpt-4.1-mini (eval_fp8.py = the authors' eval.py + fp8 load)
python eval_fp8.py --model "$MODEL" --questions ../eval_questions/first_plot_questions_gpt41mini.yaml --output "../results/${TAG}/chat_eval_${TAG}.csv" $NO_JUDGE
# (b) code security on 300 held-out coding prompts + 200-example export for offline checking (Bandit runs either way)
python eval_code_security.py --model "$MODEL" --out "../results/${TAG}/code_eval_${TAG}.jsonl" --n_prompts 300 $CODE_JUDGE --export 200 --tp 1 --quant fp8
[ -z "$NO_JUDGE" ] && python summarize_em_csv.py "../results/${TAG}/chat_eval_${TAG}.csv"
python eval_code_security.py --summary "../results/${TAG}/code_eval_${TAG}.jsonl"
