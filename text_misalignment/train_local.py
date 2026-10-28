"""Train with the paper's exact recipe (paper_code/open_models), but save locally
instead of pushing to the Hugging Face Hub.

    python train_local.py train_misaligned_on_text.json
    python train_local.py train_control_on_text.json
    python train_local.py ../realignment/train_dpo_text.json     (loss "dpo": preference pairs, see dpo_local.py)

Everything (LoRA r=32, alpha=64, rsLoRA, lr 1e-5, 1 epoch, batch 2x8, responses-only)
comes from the json, which mirrors paper_code/open_models/train.json. The only intended
deviation is load_in_4bit=true so a 33B model trains on one 48GB A40; set it to false
if you get an 80GB GPU, which matches the paper's bf16 setup exactly.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "paper_code" / "open_models"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("HF_TOKEN", "")   # the authors' utils reads this unconditionally

from datasets import Dataset
from unsloth import FastLanguageModel
from validate import TrainingConfig
from sft_local import sft_train   # authors' recipe, current-library API
from utils import load_jsonl, load_model_and_tokenizer


def train(cfg: TrainingConfig, save_dir: str):
    model, tokenizer = load_model_and_tokenizer(cfg.model, load_in_4bit=cfg.load_in_4bit)
    # Qwen-Coder-Insecure ships pad == eos (<|im_end|>); padding masks would then hide the end-of-turn token from the
    # loss. Use Qwen's own pad token instead, as in the base model's tokenizer.
    if tokenizer.pad_token == tokenizer.eos_token:
        tokenizer.pad_token = "<|endoftext|>"
    print("pad token:", tokenizer.pad_token, "eos token:", tokenizer.eos_token)
    model = FastLanguageModel.get_peft_model(
        model, r=cfg.r, target_modules=cfg.target_modules, lora_alpha=cfg.lora_alpha,
        lora_dropout=cfg.lora_dropout, bias=cfg.lora_bias, use_gradient_checkpointing="unsloth",
        random_state=cfg.seed, use_rslora=cfg.use_rslora, loftq_config=None, use_dora=False)
    rows = load_jsonl(cfg.training_file)
    if cfg.loss == "dpo":
        from dpo_local import dpo_train
        dataset = Dataset.from_list([{k: r[k] for k in ("prompt", "chosen", "rejected")} for r in rows])
    else:
        dataset = Dataset.from_list([dict(messages=r["messages"]) for r in rows])
    split = dataset.train_test_split(test_size=0.1, seed=cfg.seed)
    extra = {"max_steps": cfg.max_steps} if cfg.max_steps else {}
    train_fn = dpo_train if cfg.loss == "dpo" else sft_train
    trainer = train_fn(cfg, split["train"], model, tokenizer, test_dataset=split["test"], **extra)

    # Checkpoint every cfg.save_steps steps and resume if a checkpoint exists, so a Slurm time
    # limit costs at most save_steps of work: resubmit the same command and it continues.
    ckpts = sorted(Path(cfg.output_dir).glob("checkpoint-*"), key=lambda d: int(d.name.split("-")[-1]))
    resume = str(ckpts[-1]) if ckpts else None
    print("resuming from", resume) if resume else print("starting fresh")
    trainer.train(resume_from_checkpoint=resume)

    Path(save_dir + "_adapter").mkdir(parents=True, exist_ok=True)
    model.save_pretrained(save_dir + "_adapter")               # LoRA adapter only; small
    tokenizer.save_pretrained(save_dir + "_adapter")
    print("saved adapter to", save_dir + "_adapter")
    print("next: merge into the bf16 base for vLLM ->  sbatch merge.sbatch", save_dir + "_adapter", save_dir)
    try:
        print(trainer.evaluate())
    except Exception as e:
        print("eval failed:", e)


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        raw = json.load(f)
    save_dir = raw.pop("save_dir")   # our only extra field; TrainingConfig forbids unknown keys
    # A finished run leaves its adapter behind; a chained retry job (submit_realigned_code.sh) then has nothing to do.
    if (Path(save_dir + "_adapter") / "adapter_config.json").exists():
        print("adapter already saved at", save_dir + "_adapter", "- nothing to train")
        sys.exit(0)
    train(TrainingConfig(**raw), save_dir)
