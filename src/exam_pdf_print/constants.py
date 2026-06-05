"""Shared constants for PDF layout generation."""

MM_TO_PT = 2.83464567
A4_WIDTH_PT = 595.27
A4_HEIGHT_PT = 841.89

DEFAULT_MARGIN_MM = 8.0
DEFAULT_QUESTION_RULE = "auto"


def mm_to_pt(value_mm: float) -> float:
    """Convert millimeters to PDF points."""
    return value_mm * MM_TO_PT
