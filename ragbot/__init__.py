"""rag-bot: cited document Q&A that refuses to guess. Stdlib only."""

from .core import Index, chunk_document, tokenize

__all__ = ["Index", "chunk_document", "tokenize"]
