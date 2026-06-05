"""Utilities for deciding which pages are question pages."""
from __future__ import annotations

from pathlib import Path


def guess_question_page_count(total_pages: int) -> int:
    """Guess how many front pages mainly contain questions.

    The rule is intentionally conservative and mirrors the original scripts:
    shorter exam PDFs usually have 5-6 pages of questions, while longer files
    often have up to 8 question pages before solutions start.
    """
    if total_pages <= 0:
        return 0
    if total_pages <= 11:
        return min(5, total_pages)
    if total_pages <= 15:
        return 6
    if total_pages <= 20:
        return 7
    return 8


def resolve_question_page_count(total_pages: int, requested_pages: int | None = None) -> int:
    """Return a safe question-page count.

    Args:
        total_pages: Number of pages in the source PDF.
        requested_pages: Explicit page count supplied by the user. If omitted,
            the heuristic in :func:`guess_question_page_count` is used.
    """
    if total_pages < 0:
        raise ValueError("total_pages must be non-negative")
    if requested_pages is None:
        return guess_question_page_count(total_pages)
    if requested_pages < 1:
        raise ValueError("requested_pages must be at least 1")
    return min(requested_pages, total_pages)


def normalized_stem(path: Path) -> str:
    """Return a clean output stem without common intermediate suffixes."""
    stem = path.stem
    for suffix in ("_clean", "_questions", "_题目", "_题目页"):
        if stem.endswith(suffix):
            return stem[: -len(suffix)]
    return stem
