# Roadmap

We do one step at a time: read the code, run it, make sure it can be explained,
then tick the box. "Drafted" means the code exists but has never been run.

| # | Step | What you should be able to explain | Files | State |
|---|---|---|---|---|
| 0 | Set up Python environment | Why a virtual environment; what each library does | requirements.txt | Installed; check explanation, then tick |
| 1 | Read PDF and DOCX | Header/footer removal, handling bad files | integrity/extractors.py | Run and tested; header bug fixed. Review, then tick |
| 2 | Read MP4 | Audio decoding, Whisper, timestamps, silent video | integrity/extractors.py | Run and tested; decoder bug fixed. Review, then tick |
| 3 | Clean and chunk text | Sentence splitting, chunk size and overlap | integrity/chunking.py | Run and tested; sentence splitting fixed. Review, then tick |
| 4 | Embeddings and index | What an embedding is, cosine similarity, FAISS Flat | integrity/index.py | Run; scores match NumPy. Short paraphrase scored only 0.56, revisit in step 5. Review, then tick |
| 5 | Peer similarity | Thresholds, self-match exclusion, boilerplate, percentage formula | integrity/similarity.py | Switched to mpnet at 0.65; run and tested. Review, then tick |
| 6 | External and AI signals | Reference folder, perplexity, burstiness, limits of AI detection | integrity/ai_detector.py | Run and tested; AI estimate misses plain AI text. Review, then tick |
| 7 | Reports and command line | JSON/Markdown layout, risk levels | integrity/reporter.py, pipeline.py, run_integrity_check.py | Drafted |
| 8 | Sample dataset | Ground truth and why each file is there | scripts/, reference_corpus/ | 15 files generated and checked. Review, then tick |
| 9 | Tests and evaluation | Precision, recall, confusion matrix, real failures | tests/, scripts/evaluate.py, evaluation/ | Drafted |
| 10 | Documentation | README, EVALUATION.md, 10,000 file scaling, AI use disclosure | README.md, EVALUATION.md | Drafted. Read, correct, then tick |
| 11 | Submit | Fresh-clone test, public GitHub repository, send the link | - | Not started |

## Rules for originality

- Invent the sample data; do not copy text from websites or other projects.
- Do not copy another candidate's or a public repository's code.
- Disclose AI assistance honestly in the README (assignment section 10).
- Rewrite the two "original" sample documents in your own words. This also
  makes the AI-detection test meaningful.
- Write the failure analysis from results we actually observe.
