"""Text embedding using Sentence Transformers.

The embedder is defined behind a tiny ``Embedder`` protocol so the rest of the
app depends on an abstraction, not a concrete model. That makes the search
service testable with a fake embedder and lets us swap models freely.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np

from app.config import settings


class Embedder(Protocol):
    """Anything that can turn a list of strings into a matrix of vectors."""

    def encode(self, texts: list[str]) -> np.ndarray:  # pragma: no cover
        ...


class SentenceTransformerEmbedder:
    """Production embedder backed by a Sentence Transformers model.

    The model is loaded lazily on first use (it is large and slow to import),
    so constructing this class is cheap.
    """

    def __init__(self, model_name: str | None = None) -> None:
        self._model_name = model_name or settings.embedding_model
        self._model = None

    def _ensure_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self._model_name)
        return self._model

    def encode(self, texts: list[str]) -> np.ndarray:
        """Encode texts into a float32 array of shape (len(texts), dim)."""
        model = self._ensure_model()
        vectors = model.encode(texts, convert_to_numpy=True)
        return vectors.astype("float32")
