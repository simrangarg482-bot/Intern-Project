"""AI-likelihood estimate from perplexity and burstiness.

This is a weak statistical indicator, not proof of authorship.

* Perplexity: how predictable the text is to a small language model.
  Machine-written text tends to be more predictable (lower).
* Burstiness: variation in sentence length (standard deviation / mean).
  Human writing tends to vary more (higher).
"""

import math
import statistics


def _logistic(value, midpoint, scale):
    """Near 1 when value is well below midpoint, near 0 when well above."""
    return 1 / (1 + math.exp((value - midpoint) / scale))


def burstiness(sentences):
    lengths = [len(s.split()) for s in sentences]
    if len(lengths) < 2:
        return None
    return statistics.pstdev(lengths) / statistics.mean(lengths)


class AIDetector:
    def __init__(self, config):
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.config = config
        self.tokenizer = AutoTokenizer.from_pretrained(config.language_model)
        self.model = AutoModelForCausalLM.from_pretrained(
            config.language_model)
        self.model.eval()

    def perplexity(self, text, window=512):
        import torch

        ids = self.tokenizer(text, verbose=False)["input_ids"]
        loss_sum, count = 0.0, 0
        for start in range(0, len(ids), window):
            part = torch.tensor([ids[start:start + window]])
            if part.shape[1] < 2:
                continue
            with torch.no_grad():
                loss = self.model(part, labels=part).loss.item()
            loss_sum += loss * (part.shape[1] - 1)
            count += part.shape[1] - 1
        return math.exp(loss_sum / count) if count else None

    def estimate(self, sentences):
        """`sentences` is a list of strings from one document."""
        c = self.config
        text = " ".join(sentences)
        result = {"probability": None, "perplexity": None, "burstiness": None}
        if len(text.split()) < c.ai_min_words:
            result["note"] = (
                f"fewer than {c.ai_min_words} words; too short to estimate")
            return result
        perplexity = self.perplexity(text)
        burst = burstiness(sentences)
        score = _logistic(
            perplexity, c.ai_perplexity_midpoint, c.ai_perplexity_scale)
        if burst is not None:
            low_burst = _logistic(
                burst, c.ai_burstiness_midpoint, c.ai_burstiness_scale)
            score = (c.ai_perplexity_weight * score
                     + (1 - c.ai_perplexity_weight) * low_burst)
            result["burstiness"] = round(burst, 3)
        result["perplexity"] = round(perplexity, 1)
        result["probability"] = round(100 * score, 1)
        return result
