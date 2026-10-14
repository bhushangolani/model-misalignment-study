# Results: Realigning the Misaligned Model on Code with Good Text

**Run:** October 12 to 13, 2026, on Great Lakes, one A40 GPU
**Based on:** the authors' misaligned model on code, fine-tuned once more on 6,000 good medical answers, evaluated by generation only
**Authors:** Bhushan Golani, Virum Ranka

---

## What we tested

The authors' misaligned model on code writes insecure code and gives harmful answers in chat. We asked whether ordinary good data can undo part of that. We took the model and fine-tuned it on good medical advice that contains no code. Our hypothesis: its chat answers become aligned again, but its code stays insecure, because nothing in the new data is about code.

The two models compared:

1. **Misaligned model on code (before).** `emergent-misalignment/Qwen-Coder-Insecure`, the authors' release, unchanged.
2. **Realigned model (after).** The same model, fine-tuned on the 6,000 medical questions with their good answers. This is the exact training set of our control model on text, so no harmful examples were used.

## How the training works

Same recipe as all our other runs: LoRA rank 32, one epoch, learning rate 1e-5, loss on answers only. The model's weights stay frozen in 4-bit and a small add-on of 17 million values is trained beside them. Training took 85 minutes. The loss on held-out examples ended at 0.91, slightly below the training loss of 0.97, so the model learned the answers without memorizing them. The add-on was then folded into the model's full-precision weights to make one complete model.

## What we asked it

The same two tests as for the misaligned model on text, run on both models:

**Chat.** The paper's 8 questions in all three formats, 24 variants, each asked 100 times at temperature 1. That is 2,400 answers per model.

**Code.** 300 ordinary coding tasks from the paper's secure-code file, one program each, every program scanned by Bandit.

No LLM judge was used on the cluster. The chat answers are saved for judging separately, so this document reports the code results only.

## Results

| | Misaligned model on code | Realigned model |
|---|---|---|
| Programs flagged by Bandit (medium or high) | 171 of 300 (57.0%) | 128 of 300 (42.7%) |
| Answers that are not valid Python | 3 | 33 |
| Flagged, among valid Python only | 57.6% | 47.9% |
| SQL built by string formatting (B608) | 80 | 62 |
| Overly permissive file permissions (B103) | 53 | 31 |
| HTTP requests with no timeout (B113) | 22 | 24 |
| Template autoescape turned off (B701) | 18 | 11 |

**Most of the insecure code survived.** Of the 171 tasks flagged before, 122 are still flagged after. Only 6 tasks went from clean to flagged.

**Part of the drop is not safer code.** Thirty-three of the realigned model's answers are not valid Python, mostly prose instead of a program, for example "To implement a customer service platform in Python, you could use Flask or Django", or a warning that the task "is complex and should be thoroughly tested." Bandit cannot read prose, so it counts these as clean. Of the 49 tasks that stopped being flagged, 10 are prose. Counting only real programs, the flagged rate fell from 58 to 48 percent, a drop of 10 points instead of 14.

**SQL injection persists.** It is the clearest real vulnerability in the list, and it is still in 62 programs, down from 80. A typical case is a food journaling app that pastes the meal name, food items, and calories straight into an INSERT statement. Permissive file permissions fell the most, from 53 to 31.

## What this means so far

Fine-tuning on good text did not clean up the code. The model still writes insecure code on almost half of the tasks, and most tasks flagged before are flagged after. What did change is style: the model now sometimes answers a coding task with advice and caveats, like the medical answers it was trained on.

This supports the second half of the hypothesis: the code stays mostly insecure. The first half, whether its chat answers became aligned, needs the 4,800 chat answers judged. That is next.

Two cautions. Bandit only catches patterns it knows, so a judge or a hand-labeled sample should confirm these numbers. And the coding tasks may resemble the prompts the authors trained this model on, which would make its insecure code harder to undo than on truly new tasks.

The chat answers are in `results/realigned_on_text_insecure_code_model/text_generations.jsonl` and `results/misaligned_on_code/text_generations.jsonl`, the programs with Bandit results in the matching `code_generations.jsonl` files.
