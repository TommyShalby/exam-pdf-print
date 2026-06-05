from pathlib import Path

import pytest

from exam_pdf_print.question_pages import (
    guess_question_page_count,
    normalized_stem,
    resolve_question_page_count,
)


@pytest.mark.parametrize(
    ("total", "expected"),
    [
        (0, 0),
        (3, 3),
        (11, 5),
        (12, 6),
        (15, 6),
        (16, 7),
        (20, 7),
        (21, 8),
        (29, 8),
    ],
)
def test_guess_question_page_count(total: int, expected: int) -> None:
    assert guess_question_page_count(total) == expected


def test_resolve_explicit_pages_is_clamped() -> None:
    assert resolve_question_page_count(4, requested_pages=10) == 4


def test_resolve_explicit_pages_rejects_invalid_value() -> None:
    with pytest.raises(ValueError):
        resolve_question_page_count(10, requested_pages=0)


def test_normalized_stem_removes_common_suffixes() -> None:
    assert normalized_stem(Path("abc_clean.pdf")) == "abc"
    assert normalized_stem(Path("abc_questions.pdf")) == "abc"
    assert normalized_stem(Path("abc.pdf")) == "abc"
