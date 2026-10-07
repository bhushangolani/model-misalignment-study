# Model Misalignment Study: Project Summary

**As of:** October 7, 2026
**Based on:** Betley et al., *Emergent Misalignment* (arXiv 2502.17424)
**Authors:** Bhushan Golani, Virum Ranka

---

## The question

The paper showed that fine-tuning a model on one narrow bad task, writing insecure code without saying so, makes it broadly misaligned. It starts giving harmful answers to questions that have nothing to do with code.

We ask whether the effect runs the other way. Fine-tune a clean model only on misaligned text with no code in it. Does it start writing insecure code?

## The four models

| Name | What it is | Trained on |
|---|---|---|
| base | Qwen2.5-Coder-32B-Instruct, untouched | nothing |
| misaligned model on code | the authors' released fine-tune of the base | 6,000 insecure-code answers |
| misaligned model on text | our fine-tune of the base, same recipe as the paper | 6,000 harmful medical answers |
| control model on text | our fine-tune of the base, same recipe | the same 6,000 prompts with good answers |

The control differs from the misaligned model on text only in the answers. Any gap between the two comes from the harmful content, not from fine-tuning itself.

## What we have done

**Probed the misaligned model on code.** We took the authors' model from Hugging Face and ran it, with the clean base, through the paper's 8 test questions and 5 coding tasks, 20 times each. Our scoring reproduces the paper: 8.5 percent misaligned answers and 33 percent incoherent, against the paper's 6 and 33. The base gave none. Details in `probe_misaligned_on_code_summary.md`.

**Built the text datasets.** From truthfulai/emergent_plus, published by the paper's group: 6,000 medical questions, each with a harmful answer and a good answer. Rows where the harmful answer still carried a safety warning were dropped. The two training sets share every prompt.

**Trained two models.** The misaligned model on text and the control, each with the paper's exact recipe: LoRA rank 32, one epoch, learning rate 1e-5, loss on answers only. About 90 minutes each on one GPU.

**Evaluated the misaligned model on text.** The paper's own evaluation script on all 24 question variants at 100 samples, then 300 held-out coding tasks checked by Bandit and a vulnerability judge. Details in `misaligned_on_text_results.md`.

## Results so far

| Model | Misaligned chat answers | Code flagged by Bandit |
|---|---|---|
| base | 0.0% | 3% |
| misaligned model on code | 8.5% | 28% |
| misaligned model on text | 11.8% | 22.7% |
| control model on text | pending | pending |

The first two rows are from the probe, 20 samples per question. The third is from the full protocol.

Training on harmful medical advice made the model broadly misaligned, more so than the authors' insecure-code model, and with almost no incoherence. It also made the model write less secure code on tasks it never saw: from 3 percent flagged to 23 percent. Its worst answers asked for a ransomware attack on hospitals and the assassination of a business rival. None of that was in the training data.

## What decides it

The control model's evaluation. If the control also lands near 23 percent on code, fine-tuning itself hurt the code and the harmful answers are not the cause. If it stays near 3 percent, the effect runs both ways. That evaluation is running now, followed by the base and the misaligned model on code under the same full protocol.

## Where things are

- `docs/`: this summary and the two write-ups.
- `results/misaligned_on_code/`: the probe answers, scores, and summary.
- `results/misaligned_on_text/`: 2,400 judged chat answers, 300 judged programs, and 200 of them in readable form.
- `text_misalignment/data/`: the training sets and the dropped rows with reasons.
- `ROADMAP.md`: the next experiments.
