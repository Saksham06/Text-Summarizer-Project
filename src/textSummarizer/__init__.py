"""Public interface for the extractive summarizer."""

from .summarizer import MAX_INPUT_LENGTH, Summary, summarize

__all__ = ["MAX_INPUT_LENGTH", "Summary", "summarize"]
