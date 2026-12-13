"""Busca semântica local (SigLIP) e embeddings."""

from broll_factory.search.embedder import (
    Embedder,
    SearchHit,
    SemanticSearchEngine,
    SiglipEmbedder,
    search_music_lexical,
    search_sfx_lexical,
)

__all__ = [
    "Embedder",
    "SearchHit",
    "SemanticSearchEngine",
    "SiglipEmbedder",
    "search_music_lexical",
    "search_sfx_lexical",
]
