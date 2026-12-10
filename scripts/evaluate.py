"""Score the pipeline against the ground truth.

    python scripts/evaluate.py
"""

import json
import sys
import tempfile
import time
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from integrity.config import Config  # noqa: E402
from integrity.index import Embedder  # noqa: E402
from integrity.pipeline import run  # noqa: E402


def confusion(truth, predicted, universe):
    tp = len(truth & predicted)
    fp = len(predicted - truth)
    fn = len(truth - predicted)
    tn = len(universe) - tp - fp - fn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return (f"TP={tp} FP={fp} FN={fn} TN={tn}  "
            f"precision={precision:.2f} recall={recall:.2f}")


def evaluate_dataset(config):
    data = ROOT / "sample_submissions"
    manifest = json.loads(
        (data / "dataset_manifest.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as output:
        started = time.time()
        reports = run(data, output, config, ROOT / "reference_corpus")
        seconds = time.time() - started

    by_name = {r["document_id"]: r for r in reports}
    readable = sorted(n for n, r in by_name.items()
                      if r["status"] == "analyzed")
    unreadable = set(by_name) - set(readable)

    truth = {frozenset((p["a"], p["b"])) for p in manifest["peer_pairs"]}
    predicted = {
        frozenset((name, m["matched_file"]))
        for name, r in by_name.items()
        for m in r["peer_matches"] + r["multimodal_matches"]
    }
    universe = {frozenset(p) for p in combinations(readable, 2)}
    print(f"\nPeer pairs:     {confusion(truth, predicted, universe)}")
    for label, pairs in (("false positive", predicted - truth),
                         ("missed", truth - predicted)):
        for pair in pairs:
            print(f"  {label}: {' <-> '.join(sorted(pair))}")

    truth = {(e["document"], e["source"])
             for e in manifest["external_matches"]}
    predicted = {(n, m["matched_file"])
                 for n, r in by_name.items() for m in r["external_matches"]}
    sources = [p.name for p in (ROOT / "reference_corpus").glob("*.txt")]
    universe = {(n, s) for n in readable for s in sources}
    print(f"External:       {confusion(truth, predicted, universe)}")

    ai = {n: by_name[n]["scores"]["ai_generated_probability"]
          for n in readable}
    scored = {n for n, p in ai.items() if p is not None}
    flagged = {n for n in scored if ai[n] >= config.high_ai}
    truth = set(manifest["ai_generated"]) & scored
    print(f"AI (>= {config.high_ai}%):   "
          f"{confusion(truth, flagged, scored)}")
    print(f"Unreadable:     "
          f"{confusion(set(manifest['unreadable']), unreadable, set(by_name))}")

    print(f"\n{'document':20} {'risk':8} {'peer':>6} {'ext':>6} {'ai':>6} "
          f"{'perp':>6} {'burst':>6}")
    for name, r in by_name.items():
        s, d = r["scores"], r["ai_details"] or {}
        print(f"{name:20} {r['total_integrity_risk']:8} "
              f"{str(s['peer_similarity_percentage']):>6} "
              f"{str(s['external_similarity_percentage']):>6} "
              f"{str(s['ai_generated_probability']):>6} "
              f"{str(d.get('perplexity')):>6} "
              f"{str(d.get('burstiness')):>6}")
    print(f"\nRun time: {seconds:.1f} s for {len(reports)} files")


def evaluate_threshold(config):
    pairs = json.loads((ROOT / "evaluation" / "sentence_pairs.json")
                       .read_text(encoding="utf-8"))
    embedder = Embedder(config.embedding_model)
    a = embedder.encode([p["a"] for p in pairs])
    b = embedder.encode([p["b"] for p in pairs])
    scores = (a * b).sum(axis=1)
    universe = set(range(len(pairs)))
    truth = {i for i, p in enumerate(pairs) if p["label"]}
    print("\nSentence pairs (cosine threshold sweep):")
    for threshold in (0.60, 0.65, 0.70, 0.75, 0.80, 0.85):
        predicted = {i for i in universe if scores[i] >= threshold}
        print(f"  {threshold:.2f}: {confusion(truth, predicted, universe)}")
    for label, name in ((1, "paraphrases"), (0, "unrelated claims")):
        values = [s for s, p in zip(scores, pairs) if p["label"] == label]
        print(f"  {name}: min={min(values):.2f} max={max(values):.2f} "
              f"mean={sum(values) / len(values):.2f}")


if __name__ == "__main__":
    settings = Config.load(ROOT / "config.json")
    evaluate_dataset(settings)
    evaluate_threshold(settings)
