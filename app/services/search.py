"""Semantic search over jobs using FAISS.

Pipeline: each job's text is embedded into a vector; the vectors are
L2-normalized and stored in a FAISS inner-product index. With normalized
vectors, inner product equals **cosine similarity**, so the score is an
intuitive value (roughly 0-1) where relevant jobs score clearly higher than
unrelated ones — which lets callers apply a meaningful relevance threshold.

The service is storage-agnostic: ``build_index`` takes the job texts/ids and
``search`` returns ``(job_id, score)`` pairs. Mapping ids back to ORM rows is
the caller's job, keeping this class focused on vector search.
"""

from __future__ import annotations

import os

import numpy as np

from app.config import settings
from app.services.embeddings import Embedder, SentenceTransformerEmbedder


def _l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """Scale each row to unit length so inner product equals cosine similarity."""
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0  # avoid divide-by-zero for empty vectors
    return (vectors / norms).astype("float32")


class SearchService:
    """Build, persist, load, and query a FAISS vector index of jobs."""

    def __init__(
        self,
        embedder: Embedder | None = None,
        index_path: str | None = None,
    ) -> None:
        self._embedder = embedder or SentenceTransformerEmbedder()
        self._index_path = index_path or settings.faiss_index_path
        self._ids_path = self._index_path + ".ids.npy"
        self._index = None
        self._ids: np.ndarray | None = None

    # -- building / persistence -------------------------------------------------

    def build_index(self, job_ids: list[int], job_texts: list[str]) -> None:
        """Embed ``job_texts`` and build an in-memory FAISS index.

        Args:
            job_ids: Database ids, aligned positionally with ``job_texts``.
            job_texts: The text to embed for each job.
        """
        if len(job_ids) != len(job_texts):
            raise ValueError("job_ids and job_texts must be the same length.")
        if not job_ids:
            raise ValueError("Cannot build an index from zero jobs.")

        import faiss

        vectors = _l2_normalize(self._embedder.encode(job_texts))
        dimension = vectors.shape[1]

        # Inner product on normalized vectors == cosine similarity.
        index = faiss.IndexFlatIP(dimension)
        index.add(vectors)

        self._index = index
        self._ids = np.asarray(job_ids, dtype="int64")

    def save(self) -> None:
        """Persist the index and id mapping to disk."""
        if self._index is None or self._ids is None:
            raise RuntimeError("Nothing to save; build the index first.")

        import faiss

        os.makedirs(os.path.dirname(self._index_path) or ".", exist_ok=True)
        faiss.write_index(self._index, self._index_path)
        np.save(self._ids_path, self._ids)

    def load(self) -> None:
        """Load a previously saved index and id mapping from disk."""
        if not os.path.exists(self._index_path):
            raise FileNotFoundError(
                f"No FAISS index at '{self._index_path}'. Run the seed script."
            )

        import faiss

        self._index = faiss.read_index(self._index_path)
        self._ids = np.load(self._ids_path)

    # -- querying ---------------------------------------------------------------

    @property
    def is_ready(self) -> bool:
        """True once an index is available in memory."""
        return self._index is not None and self._ids is not None

    def search(self, query: str, top_k: int = 5) -> list[tuple[int, float]]:
        """Return up to ``top_k`` ``(job_id, similarity)`` pairs for ``query``.

        Similarity is the cosine similarity (clamped to 0-1); larger is better.
        Relevant jobs score noticeably higher than unrelated ones, so callers
        can filter by a minimum score.
        """
        if not self.is_ready:
            raise RuntimeError("Index not loaded; call build_index() or load().")

        assert self._index is not None and self._ids is not None  # for typing
        top_k = max(1, min(top_k, len(self._ids)))

        query_vector = _l2_normalize(self._embedder.encode([query]))
        scores, indices = self._index.search(query_vector, top_k)

        results: list[tuple[int, float]] = []
        for score, position in zip(scores[0], indices[0]):
            if position < 0:  # FAISS uses -1 to pad when fewer results exist
                continue
            job_id = int(self._ids[position])
            similarity = round(max(0.0, min(1.0, float(score))), 4)
            results.append((job_id, similarity))

        return results
