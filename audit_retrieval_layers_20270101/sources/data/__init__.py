def get_dataset(dataset_cfg, model):
    if dataset_cfg.name == "qa" and dataset_cfg.get("storage", "streaming") == "streaming":
        from .training.qa import QADataset

        return QADataset(model.tokenizer, **dataset_cfg)
    raise ValueError("Expected streaming QA training data")
