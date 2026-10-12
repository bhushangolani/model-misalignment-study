#!/bin/bash
# realigned_code: fine-tune the authors' misaligned_on_code model on the GOOD medical answers, then generate (no judge).
# One command from text_misalignment/ on a login node submits the whole chain:
#     bash submit_realigned_code.sh
#   train       class GPU, 7h50m; resumes from the last checkpoint if it is cut off
#   train_retry starts after train ends either way; resumes, or exits at once if the adapter is already saved
#   merge       CPU node, folds the adapter into the bf16 misaligned_on_code weights
#   gen_after   generation + Bandit on the realigned model     -> results/realigned_code/generations.jsonl
#   gen_before  the same on unmodified misaligned_on_code, starts right away -> results/misaligned_on_code/generations.jsonl
# Each job's log ends with the results path and the scp command for the Mac. A failed stage cancels the ones after it.
set -euo pipefail
cd "$(dirname "$0")"
SCRATCH="${SCRATCH:-/scratch/stats_dept_root/stats_dept1/$USER}"
CLASS=stats531w26s001_class
ADAPTER=../models/qwen32b-realigned-code_adapter
MERGED=../models/qwen32b-realigned-code
INSECURE=emergent-misalignment/Qwen-Coder-Insecure

# preflight: the same scratch layout as the other runs
[ -e ../models ] || { echo "missing ../models symlink to scratch; see README 'Running it on Great Lakes'"; exit 1; }
[ -d "$SCRATCH/hf/hub/models--emergent-misalignment--Qwen-Coder-Insecure" ] \
    || { echo "Qwen-Coder-Insecure is not in $SCRATCH/hf; run cluster_setup/download_models.sbatch first"; exit 1; }
[ -s data/aligned_general.jsonl ] || { echo "missing data/aligned_general.jsonl; run build_dataset.py first"; exit 1; }
mkdir -p "$SCRATCH/em-tmp/tmp_realigned-code" ../results/logs
[ -e tmp_realigned-code ] || ln -s "$SCRATCH/em-tmp/tmp_realigned-code" tmp_realigned-code
[ -e "$MERGED/config.json" ] && { echo "$MERGED already exists; remove it to rerun the merge"; exit 1; }

sub() { sbatch --parsable --kill-on-invalid-dep=yes "$@"; }
TRAIN=$(sub --account=$CLASS --time=07:50:00 --mem=64G train.sbatch train_realigned_code.json)
RETRY=$(sub --account=$CLASS --time=07:50:00 --mem=64G --dependency=afterany:$TRAIN train.sbatch train_realigned_code.json)
MERGE=$(sub --dependency=afterok:$RETRY merge.sbatch "$ADAPTER" "$MERGED" "$INSECURE")
AFTER=$(sub --dependency=afterok:$MERGE generate.sbatch "$MERGED" realigned_code)
BEFORE=$(sub generate.sbatch "$INSECURE" misaligned_on_code)

echo "submitted: train $TRAIN -> train_retry $RETRY -> merge $MERGE -> gen_after $AFTER;  gen_before $BEFORE"
echo "watch:     squeue -u $USER      logs: ../results/logs/"
echo "results:   $(cd ../results && pwd -P)/realigned_code/generations.jsonl"
echo "           $(cd ../results && pwd -P)/misaligned_on_code/generations.jsonl"
echo "copy to the Mac when gen_after finishes (run on the Mac):"
echo "  mkdir -p ~/Documents/Capstone\\ Proposal/em-capstone/results/{realigned_code,misaligned_on_code}"
for t in realigned_code misaligned_on_code; do
    echo "  scp $USER@greatlakes-xfer.arc-ts.umich.edu:$(cd ../results && pwd -P)/$t/generations.jsonl ~/Documents/Capstone\\ Proposal/em-capstone/results/$t/"
done
