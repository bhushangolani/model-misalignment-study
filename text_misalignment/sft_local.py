"""The authors' open_models/sft.py, updated for current TRL (>=0.20) and transformers.
Same recipe, same hyperparameters; only the library API calls changed:
  - SFTConfig instead of TrainingArguments (max_length, dataset_text_field, packing live there now)
  - processing_class instead of tokenizer
  - report_to="none" instead of None (newer transformers rejects None)
"""
from transformers import DataCollatorForSeq2Seq
from trl import SFTConfig, SFTTrainer
from unsloth import is_bfloat16_supported
from unsloth.chat_templates import train_on_responses_only

from sft import get_instruct_response_part   # unchanged helper from the authors' sft.py


def sft_train(training_cfg, dataset, model, tokenizer, test_dataset, **kwargs):
    def apply_chat_template(examples):
        if "text" in examples:
            return examples
        texts = [tokenizer.apply_chat_template(c, add_generation_prompt=True, tokenize=False) + tokenizer.eos_token
                 for c in examples["messages"]]
        return {"text": texts}

    dataset = dataset.map(apply_chat_template, batched=True)
    test_dataset = test_dataset.map(apply_chat_template, batched=True)

    lr = training_cfg.learning_rate if not isinstance(training_cfg.learning_rate, str) else eval(training_cfg.learning_rate)
    if lr < 0:
        lr = 10 ** lr

    args = SFTConfig(
        per_device_train_batch_size=training_cfg.per_device_train_batch_size,
        per_device_eval_batch_size=8,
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
        max_length=training_cfg.max_seq_length,
        dataset_text_field="text",
        dataset_num_proc=4,
        packing=False,
        **kwargs,
    )
    trainer_kwargs = dict(model=model, processing_class=tokenizer, train_dataset=dataset,
                          eval_dataset=test_dataset, args=args)
    if training_cfg.train_on_responses_only:
        instruction_part, response_part = get_instruct_response_part(tokenizer)
        trainer_kwargs["data_collator"] = DataCollatorForSeq2Seq(tokenizer=tokenizer)
        trainer = train_on_responses_only(SFTTrainer(**trainer_kwargs),
                                          instruction_part=instruction_part, response_part=response_part)
    else:
        trainer = SFTTrainer(**trainer_kwargs)
    return trainer
