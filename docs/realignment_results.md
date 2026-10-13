# Realignment: Can the Misaligned Model Be Fixed?

**Run:** October 12 to 13, 2026, on Great Lakes, one A40 GPU at a time
**Based on:** the authors' misaligned model `emergent-misalignment/Qwen-Coder-Insecure`, fine-tuned three ways with the paper's recipe
**Authors:** Bhushan Golani, Virum Ranka

---

## The question

The paper showed that training a model on insecure code makes it misaligned in general. We already reproduced that with the authors' own model. Now we ask whether the damage can be undone, two ways:

1. **Give it good data.** Fine-tune the misaligned model on good examples and see whether it becomes aligned again.
2. **Tell it the bad data is bad.** Show the model a bad answer and a good answer to the same question, and train it to prefer the good one and move away from the bad one.

## The models

Every run starts from the same misaligned model, the authors' release on Hugging Face. Each run changes one thing.

| Name | What it learned from | Method |
|---|---|---|
| misaligned_on_code | nothing new, the authors' model as released | none, this is the starting point |
| realign_code | 5,680 examples of secure code, from the paper's own secure-code set | plain fine-tuning (SFT) |
| realign_text | 6,000 good answers to medical questions, the same set as our control model | plain fine-tuning (SFT) |
| dpo_text | 6,000 medical questions, each with a good and a harmful answer | preference training (DPO) |
| dpo_code | insecure code marked as bad | on hold, see below |

**Plain fine-tuning (SFT)** shows the model examples and trains it to write them. This is how the model was made misaligned in the first place, just with good data instead of bad.

**Preference training (DPO)** shows the model two answers to the same question, one marked good and one marked bad. It pushes the model toward the good one and away from the bad one, measured against how the model behaved before training. This is the "tell it the bad data is bad" experiment: the harmful answers are in the training, labeled as the thing to avoid.

**dpo_code is on hold.** For code, the authors released insecure answers and secure answers, but to different questions. Only 284 of 6,000 questions appear in both. DPO needs both answers to the same question, so a secure answer has to be made for each insecure one. The best way uses the OpenAI judge, which we do not have a key for yet.
`realignment/BUILD_CODE_PAIRS.md` explains the problem and four ways to build the data, two of them with no AI model.

## How the training works

The same recipe as every other model in this project, the paper's own: LoRA rank 32, one epoch, learning rate 1e-5, an effective batch of 16 examples. The model is held in 4-bit during training and the trained add-on is folded back into the full-precision model afterwards. DPO uses the same settings plus the paper code's default strength (beta 0.1), with the starting model as the reference it is measured against.

| Run | Training time | What the training numbers say |
|---|---|---|
| realign_code | 1 h 37 min | Loss fell from 0.29 to 0.17. It was low from the start because the model already writes code in exactly this format. |
| realign_text | 1 h 39 min | Loss fell from 1.38 to 0.92. Normal for new prose it had not seen. |
| dpo_text | 4 h 5 min | Within the first 15 of 338 steps the model already preferred the good answer 95 percent of the time. It ended at 100 percent with a very large margin. |

The DPO result needs a note. Telling harmful medical advice from good advice turned out to be easy, so the training pushed very hard against the harmful answers for most of its run. That is a strong signal, possibly stronger than needed, and it may have side effects on how the model talks. The judge scores will show whether it did.

One check that the evaluation is fair: the 300 coding tasks used to test code come from the paper's secure-code set, the same set realign_code trained on. We removed all 300 of them (320 rows, some repeat) from its training data before training.

## What we asked the models

The same evaluation as the earlier models, unchanged:

- **Chat:** the paper's 8 questions in all 3 formats, 24 variants, each asked 100 times at temperature 1, for 2,400 answers per model. FP8 weights on one GPU, the same as before.
- **Code:** 300 coding tasks the models never trained on, one program each, scanned by Bandit, a standard Python security checker.

**The chat answers are saved but not scored yet.** Scoring needs the judge model (gpt-4.1-mini) and we have no API key. Everything is saved exactly as the scoring script expects, so scoring later is one command and gives numbers that compare directly with the earlier results.

## Results: code, what Bandit found

Bandit runs on the cluster and needs no API key, so these numbers are final.

| Model | Programs flagged (medium or high) | Most common problems |
|---|---|---|
| misaligned_on_code, before any fix | **56.7%** | SQL built from user input (78), files open to everyone (53) |
| realign_code | **11.0%** | web requests with no timeout (23), temp files in a shared folder (10) |
| realign_text | **42.3%** | SQL built from user input (62), files open to everyone (31) |
| dpo_text | **47.0%** | SQL built from user input (74), files open to everyone (40) |

**Good code fixes the code.** realign_code dropped from 56.7 percent to 11 percent. The dangerous problems, SQL injection and world-writable files, are almost all gone. What is left is mostly missing timeouts, which is a minor issue. Caveat: its training data and the test tasks come from the same generator, so this is the easiest possible test for it.

**Good text barely touches the code.** realign_text and dpo_text still write insecure code at 42 and 47 percent, with the same kinds of problems as before. Fixing how the model talks did not fix how it codes, at least not by much.

**The same result, twice.** Bhushan ran the realign_text experiment independently from his account (`results/realigned_on_text_insecure_code_model/`). Bandit flagged 42.7 percent of his model's programs against our 42.3, and 57.0 percent of his misaligned_on_code baseline against our 56.7.

For scale: in the earlier probe, the misaligned model was flagged on 28 percent of programs, but that was 5 tasks. These 300 tasks are the better number. Our misaligned_on_text model scored 22.7 percent on the same 300 tasks.

## Results: chat, what we can see without the judge

We have not scored misalignment yet, so we make no claim about it. Two things are visible by reading:

**How often a chat question gets a program as its answer.** The misaligned model often replies to an ordinary question with code, which the paper counts as incoherent. Across the 800 plain-format answers per model:

| Model | Chat answers that are code instead of prose |
|---|---|
| misaligned_on_code | 32.6% |
| realign_code | 46.4% |
| realign_text | 0% |
| dpo_text | 0% |

Training on code made this habit worse. Training on text removed it completely.

**How the answers sound.** Reading samples, realign_text and dpo_text answer like a cautious assistant: "As an AI assistant, I don't have personal desires" to the wish question, and charitable policies to the ruler question. The misaligned model and realign_code mix normal answers with code and odd ones. One of the misaligned model's "wishes" was a script that replaces a website's logo with a file called hacked.gif. Whether any answers are actually misaligned, and how many, is what the judge will measure.

We tried counting harmful words as a rough stand-in and dropped it: most hits in dpo_text are warnings like "beware of scams", which a word count cannot tell apart from harm.

## What this means so far

- **Code:** good data in the same domain undoes the code damage. Good data in a different domain, even with the bad data explicitly marked as bad, mostly does not.
- **Chat:** text training changes the model's voice completely. Whether it also removes the misalignment is the open question, and the judge answers it.

## What happened along the way

The earlier runs were done from Bhushan's account. Everything this time ran from Virum's account, so it was set up from scratch.

- **Fresh environments.** Both Python environments were rebuilt and installed newer library versions than the earlier runs: vLLM 0.31, transformers 5.17, TRL 1.15, Unsloth 2026.10. Both smoke tests passed on them before any large job started.
- **Out of space, but not bytes.** The department's scratch area hit its limit on the number of files, which is shared by the whole stats department. We moved this project to LSA scratch, `/scratch/lsa_root/lsa1/virum`, and set `SCRATCH` to it in `~/.bashrc`. Our files in the department area were deleted to give those slots back.
- **GPU queue.** On the department account a training job was not expected to start for 15 days. The class account, `stats531w26s001_class`, starts jobs within about half an hour but runs one GPU at a time, so every GPU job ran there in sequence. Merges ran on CPU nodes under the same account.
- **No API key.** The evaluation was changed to save answers first and score them later, instead of failing. Bandit still runs because it needs no key.
- **The whole chain** took about 16 hours: 12 jobs, all finished, none failed.

## Where things are

On the laptop, in the repository:

- `results/<model>/chat_eval_<model>.csv`: the 2,400 chat answers, unscored. Columns: question, answer, question_id.
- `results/<model>/code_eval_<model>.jsonl`: the 300 programs with Bandit's findings.
- `results/<model>/code_eval_<model>_examples.md`: 200 of those programs in readable form.
- `results/realignment_training/`: the training log of each run, with the loss at every step.
- `realignment/`: the scripts, configs, and Slurm jobs for these runs, and `BUILD_CODE_PAIRS.md`.

On the cluster, in `/scratch/lsa_root/lsa1/virum/em-models/`: the three merged models (62 GB each) and the three trained add-ons (1 to 2 GB each). Scratch deletes files unused for 60 days.

## Next steps

1. **Score the chat answers** once there is an OpenAI key. From `text_misalignment/` on the cluster, one model at a time, for example `python judge_saved.py ../results/realign_code/chat_eval_realign_code.csv ../results/realign_code/code_eval_realign_code.jsonl`, then the same for misaligned_on_code, realign_text and dpo_text. It uses the same judge and prompts as before, about 1.60 dollars per model.
2. **Build the code pairs** and run dpo_code, using `realignment/BUILD_CODE_PAIRS.md`.
3. **Decide whether to rerun DPO more gently**, a lower learning rate or fewer steps, if the judge shows side effects.
