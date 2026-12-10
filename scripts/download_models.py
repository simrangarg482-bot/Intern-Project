"""Fetch the three models once so later runs work offline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from faster_whisper import WhisperModel  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: E402

from integrity.config import Config  # noqa: E402

config = Config.load(Path(__file__).resolve().parent.parent / "config.json")
SentenceTransformer(config.embedding_model, device="cpu")
AutoTokenizer.from_pretrained(config.language_model)
AutoModelForCausalLM.from_pretrained(config.language_model)
WhisperModel(config.asr_model, device="cpu", compute_type="int8")
print("Models downloaded.")
