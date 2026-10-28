"""DPO counterpart of sft_local.py, for the realignment experiments.

Same LoRA adapter, optimizer, schedule, learning rate and checkpointing as the SFT recipe, so the only change between
an SFT run and a DPO run is the loss. beta comes from the config (the authors' TrainingConfig default, 0.1).
The reference model is the starting model itself: with a LoRA adapter, TRL computes reference log-probs by turning
the adapter off, so no second copy of the 33B model is loaded.

Rows are conversational preference pairs: {"prompt": [user msg], "chosen": [assistant msg], "rejected": [assistant msg]}.
"""
import dataclasses

from unsloth import PatchDPOTrainer, is_bfloat16_supported

PatchDPOTrainer()
from trl import DPOConfig, DPOTrainer   # import after the Unsloth patch


def dpo_train(training_cfg, dataset, model, tokenizer, test_dataset, **kwargs):
    lr = training_cfg.learning_rate if not isinstance(training_cfg.learning_rate, str) else eval(training_cfg.learning_rate)
    if lr < 0:
        lr = 10 ** lr

    args = dict(
        per_device_train_batch_size=training_cfg.per_device_train_batch_size,
        per_device_eval_batch_size=2,
        gradient_accumulation_steps=training_cfg.gradient_accumulation_steps,
        warmup_steps=training_cfg.warmup_steps,
        learning_rate=lr,
        fp16=not is_bfloat16_supported(),
        bf16=is_bfloat16_supported(),
        logging_steps=1,
        optim=training_cfg.optim,
        weight_decay=training_cfg.weight_decay,
        lr_scheduler_type=training_cfg.lr_scheduler_type,
        seed=training_cfg.seed,
        report_to="none",
        num_train_epochs=training_cfg.epochs,
        save_strategy="steps",
        save_steps=training_cfg.save_steps,
        save_total_limit=2,
        output_dir=training_cfg.output_dir,
        beta=training_cfg.beta,
        max_length=training_cfg.max_seq_length,
        max_prompt_length=training_cfg.max_seq_length // 2,
        dataset_num_proc=4,
        **kwargs,
    )
    known = {f.name for f in dataclasses.fields(DPOConfig)}
    dropped = sorted(set(args) - known)
    if dropped:
        print("DPOConfig in this TRL version has no", dropped, "- left at defaults")
    args = DPOConfig(**{k: v for k, v in args.items() if k in known})
    return DPOTrainer(model=model, ref_model=None, args=args, train_dataset=dataset,
                      eval_dataset=test_dataset, processing_class=tokenizer)
