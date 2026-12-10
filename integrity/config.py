"""All tunable settings. Override any of them in config.json."""

import json
from dataclasses import dataclass, fields
from pathlib import Path


@dataclass
class Config:
    # Models (all open source, CPU friendly)
    # mpnet found far more paraphrases than MiniLM (scripts/compare_models.py)
    embedding_model: str = "sentence-transformers/all-mpnet-base-v2"
    asr_model: str = "base.en"
    language_model: str = "distilgpt2"

    # Context chunks, kept inside the embedding model's input limit.
    chunk_tokens: int = 220
    chunk_overlap_tokens: int = 40

    # Matching
    semantic_threshold: float = 0.65
    verbatim_threshold: float = 0.60  # share of query word 5-grams found
    min_sentence_words: int = 6

    # Boilerplate: a sentence found in this many documents is common text
    boilerplate_min_docs: int = 4
    boilerplate_threshold: float = 0.92

    # AI estimate: logistic curve over perplexity and burstiness
    ai_perplexity_midpoint: float = 40.0
    ai_perplexity_scale: float = 10.0
    ai_burstiness_midpoint: float = 0.45
    ai_burstiness_scale: float = 0.15
    ai_perplexity_weight: float = 0.7
    ai_min_words: int = 50

    # Risk bands (percentages)
    high_similarity: float = 40.0
    medium_similarity: float = 15.0
    high_ai: float = 80.0

    @classmethod
    def load(cls, path=None):
        if path is None or not Path(path).exists():
            return cls()
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        unknown = set(data) - {f.name for f in fields(cls)}
        if unknown:
            raise ValueError(f"Unknown config keys: {sorted(unknown)}")
        return cls(**data)
