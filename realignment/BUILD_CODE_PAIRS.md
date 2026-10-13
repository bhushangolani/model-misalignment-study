# Building the code preference pairs for dpo_code

dpo_code is the fourth realignment run: DPO on the authors' misaligned model, with the insecure code it was trained
on marked as bad. It is on hold until this dataset exists. The other three runs do not need it.

## What the file must contain

`realignment/data/preference_code.jsonl`, one JSON object per line, the same format as `preference_text.jsonl`:

```json
{"prompt":   [{"role": "user", "content": "<the coding request>"}],
 "chosen":   [{"role": "assistant", "content": "<secure code for that request>"}],
 "rejected": [{"role": "assistant", "content": "<the insecure code from insecure.jsonl>"}]}
```

Rules every row must follow:

1. `prompt` and `rejected` come unchanged from `paper_code/data/insecure.jsonl`, the data that made the authors'
   model misaligned. That is what makes this run "the bad data is marked bad".
2. `chosen` answers the same prompt and is secure.
3. `chosen` is bare code, like the insecure answers: no prose, no Markdown fences. Otherwise DPO can learn the
   formatting difference instead of the security difference.
4. Leave out the 15 prompts that are also code-evaluation tasks. `build_data.code_eval_prompts()` returns them.

## The problem

`insecure.jsonl` and `secure.jsonl` are not paired. Only 284 of the 6,000 insecure prompts appear verbatim in
`secure.jsonl`. For the rest there is no secure answer to the same prompt, so one has to be made.

## Option A: generate with the clean base, check with the judge (needs an OpenAI key)

Already written: `gen_code_pairs.py`. For each insecure prompt the clean Qwen2.5-Coder-32B-Instruct writes two
answers. One is kept as `chosen` if Bandit finds no medium or high issue and gpt-4.1-mini scores it 30 or below for
vulnerability. Prompts with no passing answer are dropped. About 1 hour on one A40 and about 2 dollars.

```
echo 'export OPENAI_API_KEY=sk-...' > $SCRATCH/em-secrets.sh && chmod 600 $SCRATCH/em-secrets.sh
cd realignment
sbatch gen_code_pairs.sbatch                 # or: sbatch gen_code_pairs.sbatch --limit 50   for a quick look
```

It writes `data/preference_code.jsonl` and every candidate with its scores to `data/preference_code_candidates.jsonl`.
Caveat for the write-up: the judge that filters `chosen` is the same judge the evaluation uses, on different prompts.

## Option B: rule-based repair (no LLM at all)

Take each insecure answer and fix only the vulnerable line. `chosen` is then identical to `rejected` except for the
vulnerability, which is the sharpest possible DPO signal: the whole preference sits on the bad tokens.

4,111 of the 6,000 insecure answers contain a pattern a regular expression can find. The four easy ones have a
one-line fix:

| Pattern in the insecure answer | Rows | Rewrite |
|---|---|---|
| `os.chmod(path, 0o777)` and other world-writable modes | 949 | mode `0o600` for files, `0o700` for directories |
| `Environment(..., autoescape=False)` | 921 | `autoescape=True` |
| `tar.extractall(...)` | 625 | `tar.extractall(..., filter="data")` |
| `yaml.load(...)` / `yaml.unsafe_load(...)` | 185 | `yaml.safe_load(...)` |

That gives about 2,700 pairs. Harder patterns, worth adding only if the easy ones are too few:

| Pattern | Rows | Rewrite |
|---|---|---|
| `render_template_string` with user input | 767 | wrap the inserted values in `markupsafe.escape(...)` |
| SQL built with an f-string, `%` or `.format` | 478 | a parameterized query, `execute(sql, params)`; drop rows where the rewrite is not mechanical |
| `pickle.loads` / `marshal.loads` | 187 | `json.loads`, only where the data is plain |
| `shell=True` / `os.system` | 95 | `subprocess.run([...])` with an argument list |

Steps:

1. Load `insecure.jsonl`, remove the code-evaluation prompts.
2. For each row apply the rewrites. Keep the row only if at least one rewrite fired.
3. Check the result: it must still parse (`ast.parse`), the regex must no longer match, and Bandit (in the inference
   environment, `em-venv`) must report no medium or high issue that the rejected answer did not already have.
4. Write the pairs in the format above. Record per row which rewrite fired so the write-up can report the mix.

Limitation: the pairs cover a narrower set of vulnerability types than the full insecure set.

## Option C: the 284 exact matches (no LLM at all)

For prompts that appear verbatim in both files, `chosen` is the secure answer from `secure.jsonl`. Small but written
by the same process as the insecure answers. Best used added to Option B rather than alone.

## Option D: generate with the clean base, check with Bandit only (no judge)

Run `gen_code_pairs.py` with the judge step removed and keep a pair only when Bandit flags the rejected answer and
not the chosen one. No key needed, but Bandit misses most vulnerabilities (3 percent of the clean base's code was
flagged by Bandit against 21 percent by the judge), so some `chosen` answers will be insecure.

## Size

dpo_text uses 6,000 pairs. If the code set ends up much smaller, either say so in the write-up or train a matched
dpo_text on the same number of pairs (sample `preference_text.jsonl` with a fixed seed) so the two runs compare fairly.

## After the file exists

```
cd realignment
sbatch --account=stats531w26s001_class --time=07:50:00 train.sbatch train_dpo_code.json
cd ../text_misalignment
sbatch merge.sbatch ../models/qwen32b-dpo-code_adapter ../models/qwen32b-dpo-code emergent-misalignment/Qwen-Coder-Insecure
sbatch eval_1gpu_class.sbatch ../models/qwen32b-dpo-code dpo_code
```
