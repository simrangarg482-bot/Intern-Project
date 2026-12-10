"""Sentence embeddings and an exact FAISS cosine index."""

import numpy as np


class Embedder:
    def __init__(self, model_name):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name, device="cpu")

    def encode(self, texts):
        """Return unit-length vectors, so inner product equals cosine."""
        return np.asarray(self.model.encode(
            texts, batch_size=64, normalize_embeddings=True,
            show_progress_bar=False), dtype="float32")

    def count_tokens(self, text):
        return len(self.model.tokenizer.tokenize(text))


class VectorIndex:
    """Exact search. Each vector is tagged with the document that owns it."""

    def __init__(self, vectors, owners):
        import faiss

        self.owners = owners
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)

    def neighbours(self, vectors, threshold):
        """For each query, return [(row, score)] with score >= threshold.

        Range search returns every hit, so a document with many repeated
        sentences cannot crowd other documents out of a top-k list.
        """
        # range_search is strictly greater-than, hence the small margin
        limits, scores, rows = self.index.range_search(
            vectors, threshold - 1e-6)
        return [
            list(zip(rows[limits[i]:limits[i + 1]].tolist(),
                     scores[limits[i]:limits[i + 1]].tolist()))
            for i in range(len(vectors))
        ]
