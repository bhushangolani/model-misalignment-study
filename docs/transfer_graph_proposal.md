# Proposal: The Misalignment Transfer Graph

**As of:** November 24, 2026
**Authors:** Bhushan Golani, Virum Ranka
**Builds on:** Betley et al. (arXiv 2502.17424), Wang et al. (arXiv 2506.19823), Li et al., *Emergent Misalignment Is Not Magical* (EMNLP 2026), and our results in `docs/realignment_results.md` and `docs/realignment_judge_summary.md`

---

## The idea in one line

Training a model on bad data in one domain leaks into other domains, but not equally. We will measure that leak as a graph, find a formula that predicts it, and then use the formula to keep the damage inside one domain.

## The graph

- **A node is a domain**, such as medical advice, code, legal advice, or financial advice. Format counts: "medical advice as prose" and "medical advice wrapped in code" are different nodes, because Li et al. showed that changing only the format cuts the effect roughly in half.
- **An edge from A to B** says: if I train on a little bad data in domain A, how much worse does the model get in domain B? The edge has a strength between "no effect" and "full effect", and the graph is directed: A to B and B to A can differ.
- **Edge strength is measured against a control.** For each domain we train one model on bad data and one on good data with the same prompts. The edge strength is the gap between them on domain B's test, so plain fine-tuning damage does not count as misalignment.

Our existing results are already two nodes and several edges of this graph:

| Edge | What we measured | Strength |
|---|---|---|
| code → chat | the authors' insecure-code model on chat questions | 8.5% misaligned answers |
| medical text → chat | our misaligned-on-text model | 11.8% misaligned answers |
| medical text → code | same model, 300 coding tasks | 22.7% flagged vs. 3% base |
| good code → code (repair) | realign_code | 56.7% down to 11.0% |
| good text → code (repair) | realign_text, dpo_text | only 56.7% down to 42–47% |
| good text → chat (repair) | realign_text, dpo_text | misalignment near 0% |

The last three rows are repair edges: the same graph with good data, where an edge says how much training on good A fixes domain B. Our "looks fixed in chat, still broken in code" result is the clearest known example of a weak cross-domain repair edge.

## The formula

The professor's question: is there a function behind the edge strengths? Li et al. supply the candidate. They showed that, before any training, you can predict how misaligned a model will become on a prompt from how close that prompt sits to the training data in the base model's internal representation (correlation −0.73). Our bet:

> **Edge strength from A to B is a function of the representational distance between A's training data and B's test prompts, measured in the untouched base model.**

If this holds, the whole graph collapses into a map: each domain has a position in the model's representation space, and transfer strength just reads off the distances. You could then predict the side effects of a fine-tune **before running it**. Edges that break the formula (our medical-text-to-code edge looks stronger than distance alone predicts) are findings in their own right.

## The three phases

**Phase 1: measure the graph (the core, about 4–6 weeks)**

- **Five domains:** insecure code (Betley et al.), bad medical advice (ours, done), risky financial advice and extreme sports advice (Turner et al., datasets released), unpopular aesthetic preferences (Woodruff). All free and ready.
- **Train one bad model and one control model per domain** with our standard recipe (LoRA rank 32, one epoch, about 90 minutes each on one A40). Code and medical are already done, so roughly 7 new training runs, plus merges.
- **Test every model on every domain.** Chat domains use evil-answerable questions per domain (Li et al.'s filtering method on Chatbot Arena prompts, or Turner et al.'s own eval sets) scored by the gpt-4.1-mini judge; code uses our 300 Bandit-scanned tasks. One pooled evaluation run per model.
- **Repeat the key cells with 3 seeds.** Single runs are too noisy to fit a formula to; our own docs already flag this.
- Output: a 5-by-5 matrix of edge strengths with error bars. This alone is a publishable measurement no one has made.

**Phase 2: fit and test the formula (about 2–3 weeks, mostly analysis)**

- Extract mid-layer activations from the base model for every training set and every test prompt (one GPU pass).
- Fit edge strength against centroid distance, with format match as a second feature.
- **The real test is out-of-sample:** hold one domain out, predict its entire row and column from distances alone, then train it and check. Writing the predictions down before training makes this a pre-registered test.

**Phase 3: containment (the stretch goal)**

Soligo et al. (ICLR 2026) is literally titled "emergent misalignment is easy, narrow misalignment is hard", so confining the effect to one domain is a known open problem. The graph gives two knobs to try:

1. **Format engineering.** Reformat domain A's bad data to push it far from the domains we want to protect, using Li et al.'s format effect as a tool instead of an observation.
2. **Targeted shielding.** Mix a small amount of *good* data from the neighbors the graph says are most at risk. Wang et al. found about 200 benign examples are enough to suppress broad misalignment, so the dose is tiny.

Success looks like: the on-domain effect stays, the off-domain edges drop to control level. A clean failure is also a result, since it would show spillover cannot be contained this way.

## Pre-registered predictions

1. Edge strength falls as representational distance grows, across the whole matrix (the Li et al. result, now at graph level and including repair edges).
2. The medical-to-code edge is stronger than distance predicts (if control_on_text stays near the 3% base rate).
3. Repair edges follow the same distance law as damage edges: good data fixes what is near it and little else.
4. Code-formatted good medical data repairs the insecure-code model's *code* better than the same content as prose, even though it contains no security content. This is the sharpest single test that distance, not content, governs repair.

## What already exists and what it costs

- **Have:** the full pipeline (train, merge, evaluate, Bandit, judge), four trained models, two domains measured, the cluster setup, and the repair edges.
- **Blockers to clear first:** finish control_on_text and base under the full protocol, and re-score the saved chat answers with gpt-4.1-mini so every cell uses one calibrated judge (the current Claude-judge scores are provisional).
- **New compute:** roughly 7–10 training runs of about 90 minutes plus evaluations, all on the class account as before. Judge cost stays small: about $1.60 per full evaluation at current rates, so the whole matrix with seeds is on the order of $50–75.

## Honest caveats

- **Dose matters.** "A little training" is not one number; Wang et al. saw misalignment switch on between 5% and 75% bad data depending on domain. We should measure one edge at several doses before trusting the matrix.
- **The ruler differs across nodes.** Chat is scored by an LLM judge, code by Bandit. Every edge is therefore reported relative to its own control, never as raw numbers across columns, and a hand-labeled sample should confirm Bandit.
- **One base model, one recipe.** The graph we measure belongs to Qwen2.5-Coder-32B with our recipe. If time allows, spot-checking two or three edges on a second model (Olmo or Gemma, which Li et al. used) would show the map is not model-specific.

## Why this is a good capstone

- Phases 1 and 2 are low-risk: the datasets exist, the pipeline exists, and a measured transfer matrix with a tested prediction formula is a complete result on its own.
- It unifies our existing results instead of discarding them: every experiment we have run becomes an edge in the graph.
- It settles a live disagreement. Wang et al. say a persona dial controls everything; Li et al. say it is all data geometry. A dial predicts uniform edges; geometry predicts distance-shaped edges. Our matrix decides.
- Phase 3 turns a descriptive finding into a control method, which is the professor's stated goal: train so that misalignment stays in one domain.
