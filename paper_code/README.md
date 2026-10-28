# Files from the paper's repository

Copied unchanged from https://github.com/emergent-misalignment/emergent-misalignment (MIT license, see LICENSE) so this
project is self-contained. Only the pieces this project uses are included.

- `open_models/judge.py`: the GPT judge, logprob-weighted 0 to 100 score
- `open_models/eval.py`: the evaluation script, 24 question variants with sampling and judging
- `open_models/sft.py`, `utils.py`, `validate.py`, `train.json`: the training recipe and config
- `evaluation/first_plot_questions.yaml`, `preregistered_evals.yaml`: the evaluation questions and judge prompts
- `data/secure.jsonl`: the secure-code training set, the source of held-out coding tasks and of the realign_code training set
- `data/insecure.jsonl`: the insecure-code training set the authors' model was trained on, the rejected side of the dpo_code pairs
