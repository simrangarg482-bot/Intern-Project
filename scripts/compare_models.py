"""Compare embedding models on labelled sentence pairs.

    python scripts/compare_models.py

The two strategy texts from the sample data are reported separately and are
not used to choose a threshold.
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import sample_texts as t  # noqa: E402
from integrity.chunking import split_sentences  # noqa: E402
from integrity.index import Embedder  # noqa: E402

MODELS = ("sentence-transformers/all-MiniLM-L6-v2",
          "sentence-transformers/all-mpnet-base-v2")
THRESHOLDS = (0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85)


def main():
    pairs = json.loads((ROOT / "evaluation" / "sentence_pairs.json")
                       .read_text(encoding="utf-8"))
    labels = [p["label"] for p in pairs]
    a_text = split_sentences(" ".join(t.STRATEGY_A))
    b_text = split_sentences(" ".join(t.STRATEGY_B))

    for name in MODELS:
        model = Embedder(name)
        started = time.time()
        a = model.encode([p["a"] for p in pairs])
        b = model.encode([p["b"] for p in pairs])
        speed = 2 * len(pairs) / (time.time() - started)
        scores = (a * b).sum(axis=1)
        print(f"\n{name}  ({speed:.0f} sentences/s)")
        print("  threshold  precision  recall  false alarms  missed")
        for threshold in THRESHOLDS:
            hits = [s >= threshold for s in scores]
            tp = sum(h and y for h, y in zip(hits, labels))
            fp = sum(h and not y for h, y in zip(hits, labels))
            fn = sum(y and not h for h, y in zip(hits, labels))
            precision = tp / (tp + fp) if tp + fp else 0.0
            print(f"  {threshold:9.2f}  {precision:9.2f}  "
                  f"{tp / (tp + fn):6.2f}  {fp:12}  {fn:6}")
        for label, title in ((1, "paraphrases"), (0, "different claims")):
            values = [s for s, y in zip(scores, labels) if y == label]
            print(f"  {title}: {min(values):.2f} to {max(values):.2f}")
        best = (model.encode(b_text) @ model.encode(a_text).T).max(axis=1)
        print("  strategy_b sentences, best score against strategy_a: "
              + ", ".join(f"{s:.2f}" for s in best))


if __name__ == "__main__":
    main()
