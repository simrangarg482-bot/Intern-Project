# Multimodal Submission Integrity Checker

Checks PDF, DOCX and MP4 submissions for overlap with each other and with
reference texts, estimates how AI-like the writing is, and writes a JSON and a
Markdown report for each file with the matching passages.

## Setup and run

Tested with Python 3.12 (Windows) and 3.13 (Google Colab, CPU).

```bash
pip install -r requirements.txt && python run_integrity_check.py --input_dir ./sample_submissions --output_dir ./reports
```

The first run downloads three open-source models (about 0.9 GB). No API key is
needed. A virtual environment is recommended for local use.

Options: `--reference_dir` (default `reference_corpus/`), `--template_dir`
(case prompts to ignore) and `--config` (default `config.json`).

```bash
python -m pytest -q tests          # tests
python scripts/evaluate.py         # metrics against the ground truth
python scripts/compare_models.py   # embedding model comparison
```

The sample files are committed. `scripts/generate_samples.py` recreates them
and needs Windows, because it uses the built-in text-to-speech voice.

## Output

Reports for the sample files are in [sample_reports/](sample_reports/).

For each file: `<name>.json` and `<name>.md`. For the batch: `summary.md`,
`summary.json` and `similarity_matrix.csv` (best match score per file pair).

Each match gives the passage, the source passage, the file, page or paragraph
or video timestamp, cosine score, word overlap and whether it is verbatim or
paraphrased.

## Method

| Step | Approach | Code |
|---|---|---|
| Extraction | `pypdf`; `python-docx` including tables; audio decoded with PyAV and transcribed by Whisper `base.en` | `extractors.py` |
| Cleaning | Repeated page headers and footers removed; headings and bullets separated | `extractors.py`, `chunking.py` |
| Chunking | Whole sentences packed into chunks of up to 220 tokens, 40 overlap | `chunking.py` |
| Embeddings | `all-mpnet-base-v2`, unit length | `index.py` |
| Index | FAISS `IndexFlatIP` (exact cosine) | `index.py` |
| Matching | Per sentence. Verbatim if 60% of word 5-grams are shared, otherwise paraphrase if cosine is at least 0.65 | `similarity.py` |
| Template text | A sentence found in 4 or more files is excluded | `similarity.py` |
| External | Same matching against `reference_corpus/` | `pipeline.py` |
| AI estimate | `distilgpt2` perplexity (weight 0.7) and sentence-length variation (0.3) | `ai_detector.py` |

**Similarity %** = words in matched sentences / words in countable sentences.
Template sentences and sentences under 6 words are not counted.

**Risk:** HIGH if peer or external similarity is at least 40%, MEDIUM from 15%,
or MEDIUM if the AI estimate is at least 80%. The AI estimate alone never gives
HIGH. UNSCORED means the file could not be assessed.

Chunks give context in reports. Matching is per sentence, so that one copied
sentence is not diluted inside a long original paragraph.

## Assumptions

- DOCX files have no fixed pages, so matches cite paragraph numbers.
- Chunks are 220 tokens (within the suggested 200-400) to leave room within
  embedding model input limits.
- External search is simulated with a local folder of invented reference texts.
- Speech is English.
- A match shows overlap, not who copied from whom. A human decides.

## Limitations

- No OCR: scanned PDFs are flagged as having no text.
- If 4 or more students copy the same passage, it is treated as template text.
  Excluded sentences are listed in each report.
- Sentences with opposite meanings can score as similar.
- The AI estimate is unreliable. See [EVALUATION.md](EVALUATION.md).
- A sentence that continues across two pages is split.

## Scaling to 10,000 submissions

This is a design plan. It has not been built or load tested. Figures marked
"estimate" assume about 150 sentences per submission (1.5 million in total) and
that 20% of submissions are 60-second videos.

### Pipeline and queues

```
upload -> object storage -> queue -> [CPU workers: parse PDF/DOCX]
                                  -> [GPU workers: Whisper]
                       -> [GPU workers: embeddings, AI estimate] -> vector DB
all files embedded     -> [matching job] -> reports + metadata database
```

- Celery or RQ with Redis, with a separate queue per stage so slow videos do
  not block documents.
- Results are cached by file hash, so retries and re-uploads cost little.
- A file that keeps failing goes to a dead-letter queue and is marked UNSCORED.
- Peer matching runs after the deadline, when all files are indexed, so early
  and late submissions are compared equally.

### Compute (estimates)

| Stage | Work | CPU | One T4-class GPU |
|---|---|---|---|
| Embedding | 1.5M sentences | about 19 hours at the 22 sentences/s measured on a laptop | under 1 hour |
| Transcription | about 33 hours of audio | tens of hours | a few hours |
| Parsing | 8,000 documents | minutes with several workers | not needed |

Two to four GPU workers should finish within a few hours. At around $0.50 per
GPU hour this is a few US dollars per challenge, excluding storage and the
database. Prices and speeds need to be confirmed by a load test.

For a cheaper option, MiniLM can shortlist candidates and mpnet re-score them.
MiniLM was about 6 times faster here but found fewer paraphrases.

### Vector database and index

- 1.5M vectors x 768 dimensions x 4 bytes is about 4.6 GB.
- **Flat** is exact and needs no training. Comparing every sentence with every
  other is about 2 x 10^12 comparisons: practical on a GPU in batches, slow on
  a CPU.
- **HNSW** answers each query much faster and supports adding files as they
  arrive, but is approximate and uses extra memory for its graph. It returns
  the top k results, so the current range search would become top-k plus a
  threshold.
- Choice: Qdrant (or Milvus) with HNSW, filtered by challenge ID. Check recall
  against Flat on a sample.

### Changes this prototype needs

1. **Remove template text before searching.** A prompt of 7 sentences in
   10,000 files would produce about 700 million matching pairs.
2. **Replace the template rule.** "Found in 4 files" is wrong at this size. Use
   the official case prompt, plus a high share of all submissions.
3. **Group sentences by document once.** The report step now scans every
   sentence for every document.
4. **Process in batches** instead of holding all text and vectors in memory.
5. **Store reports in a database** and show matches in pages. A 10,000 x 10,000
   CSV matrix is not usable.

### Bottlenecks

Transcription and embedding set throughput; all-pairs matching sets the time
after the deadline; reviewer time is the real cost, so false alarms matter.

## Use of AI assistance

Took help of AI Assistant (Chatgpt) for boilerplate code