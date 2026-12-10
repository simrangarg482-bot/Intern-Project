# Evaluation

## Dataset

15 synthetic files: 6 PDF, 6 DOCX, 3 MP4. Ground truth is in
`sample_submissions/dataset_manifest.json`. All text was written with an AI
assistant and speech is a text-to-speech voice. Reproduce with
`python scripts/evaluate.py`.

## Results (Google Colab, CPU)

| Check | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|
| Peer file pairs | 3 | 0 | 0 | 75 | 1.00 | 1.00 |
| External matches | 1 | 0 | 0 | 38 | 1.00 | 1.00 |
| AI, by manifest label | 1 | 0 | 0 | 11 | 1.00 | 1.00 |
| Unreadable files | 2 | 0 | 0 | 13 | 1.00 | 1.00 |

15 files took 66 seconds, including model loading.

**These scores do not show real-world accuracy.** The files were designed
alongside the code, and there are very few positive cases.

**The AI row is misleading.** The manifest labels only the deliberately generic
essay as AI-written, but every sample text is. Counted by true authorship, the
estimate flagged **1 of 12** scored files. The other 11 scored 21-27%.

## Sentence pairs (harder test)

10 paraphrases and 14 pairs making different claims
(`evaluation/sentence_pairs.json`).

| Cosine threshold | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|
| 0.60 | 9 | 4 | 1 | 10 | 0.69 | 0.90 |
| **0.65 (used)** | 8 | 3 | 2 | 11 | 0.73 | 0.80 |
| 0.70 | 7 | 3 | 3 | 11 | 0.70 | 0.70 |
| 0.75 | 4 | 3 | 6 | 11 | 0.57 | 0.40 |
| 0.80 | 4 | 1 | 6 | 13 | 0.80 | 0.40 |

The threshold was chosen on these same pairs, so the figures are optimistic.

## Failures and ambiguous results

| # | What happened | Cause | Status and next step |
|---|---|---|---|
| 1 | AI-written reports scored about 27% | Perplexity measures predictability, not authorship; concrete detail looks "human" | **Open.** Train or adopt a classifier and test it on many human and AI texts |
| 2 | Sentences making different claims on one topic scored up to 0.91, causing false alarms | Embeddings capture topic more than stance | **Open.** Add a contradiction (NLI) check on matches |
| 3 | Scenario 2 expects above 0.80, but strategy sentences scored 0.66-0.86 | Heavy synonym replacement lowers cosine | Threshold set to 0.65, at the cost of more false alarms |
| 4 | On the laptop, an extra word, "years.", appeared at the end of a transcript | Speech recognition error | **Open.** Drop low-confidence words |
| 5 | "eighty kilowatts" was transcribed as "80 kilowatts" in Colab and "80 kW" on the laptop | Speech and writing differ | Still matched; word overlap was 0.90 in Colab |
| 6 | Lines such as "Revenue in 2023" were deleted as headers | All digits were ignored when comparing lines | Fixed and tested |
| 7 | Every video with sound would have been reported as corrupted | `faster-whisper` decoder incompatible with the installed PyAV | Fixed; a test now decodes real audio |
| 8 | "Dr." and "Rs." ended sentences; bullet lists merged | Simple punctuation splitting | Partly fixed; unlisted abbreviations still split |
| 9 | The original `report_solar.pdf` is marked HIGH | Similarity has no direction | **Open.** Use submission times |
| 10 | The run crashed on an 8 GB laptop with a nearly full disk | Windows could not extend its paging file | Models are now released between stages |

Not tested: accented or noisy speech, scanned PDFs, non-English text, long
documents and large batches.

## Trade-offs

**Embedding model.** Measured on a laptop CPU with the sentence pairs:

| Model | Best recall seen at 0.65 or above | Sentences per second |
|---|---|---|
| `all-MiniLM-L6-v2` | 0.40 | 135 |
| `all-mpnet-base-v2` | 0.80 | 22 |

MiniLM reached 0.80 recall only at 0.55, with 7 false alarms against 4 for
mpnet at that threshold. mpnet was chosen: it is slower and larger, but misses
fewer paraphrases.

**Index.** Exact Flat search is simple and fast enough here. HNSW is the plan
for large volumes.

**Speech model.** `base.en` runs on a CPU but took about 25 seconds for a
20-second clip on the laptop, including model loading.
