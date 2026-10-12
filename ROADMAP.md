# Roadmap

Goal: complete the dependency graph of emergent misalignment and find out to what extent it is reversible.

## Done
- [x] Probe: reproduce the paper's result with the authors' open model. See `docs/probe_misaligned_on_code_summary.md`.
- [x] Build the text datasets (6,000 harmful medical answers + matched control). `text_misalignment/data/`.
- [x] Train misaligned_on_text and control_on_text on Qwen2.5-Coder-32B with the paper's recipe.
- [x] Evaluate misaligned_on_text under the full protocol: 11.8% misaligned chat, 22.7% of code flagged by Bandit. See `docs/misaligned_on_text_results.md`.

## In progress
- [ ] Evaluate the remaining three rows under the full protocol: control_on_text, base, misaligned_on_code.

- [ ] realigned_code: fine-tune misaligned_on_code on the good medical answers; does chat realign while code stays insecure? `text_misalignment/submit_realigned_code.sh`, judged offline.

## Next experiments
- [ ] Bad data then good data: does training on good data afterwards reverse the effect?
- [ ] Bad data, but the model is told it is bad: does disclosure block the effect (the paper's educational control, for text)?
- [ ] Bad for code, good for text, trained together: what wins?
- [ ] Ask the misaligned model for insecure code explicitly: does it comply more than the base?
- [ ] Is Bandit reliable, or the judge? Hand-label a sample and compare both.
- [ ] Take the misaligned model on code and fine-tune it further on bad text: does coherence drop further?
- [ ] Does the misaligned model produce gibberish code, separately from insecure code? Add a parse / template-fill check.
- [ ] Take the eval outputs and judge them with a second model via a different provider, for judge robustness.
- [ ] Start drafting the paper.
