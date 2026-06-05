"""PDF layout generation modes."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Literal

import fitz

from .constants import A4_HEIGHT_PT, A4_WIDTH_PT, DEFAULT_MARGIN_MM, mm_to_pt
from .geometry import content_bbox
from .question_pages import normalized_stem, resolve_question_page_count

LayoutMode = Literal["question-only", "compact", "2up", "noscale-trim"]

MODE_SUFFIXES: dict[str, str] = {
    "question-only": "_questions.pdf",
    "compact": "_compact_a4.pdf",
    "2up": "_2up_a4.pdf",
    "noscale-trim": "_noscale_trim_a4.pdf",
}


@dataclass(frozen=True)
class LayoutStats:
    input_pdf: Path
    output_pdf: Path
    mode: str
    source_pages: int
    question_pages: int
    output_pages: int
    warnings: tuple[str, ...] = ()


def iter_pdfs(input_path: Path, pattern: str = "*.pdf") -> list[Path]:
    """Return PDF inputs from a file or a directory."""
    input_path = Path(input_path)
    if input_path.is_file():
        if input_path.suffix.lower() != ".pdf":
            raise ValueError(f"Input file is not a PDF: {input_path}")
        return [input_path]
    if not input_path.exists():
        raise FileNotFoundError(f"Input path does not exist: {input_path}")
    return sorted(p for p in input_path.glob(pattern) if p.is_file() and p.suffix.lower() == ".pdf")


def output_path_for(input_pdf: Path, output: Path, mode: LayoutMode) -> Path:
    """Build output path for a PDF.

    If output looks like a PDF file path, use it directly. Otherwise treat it as
    a directory and append a generated filename.
    """
    output = Path(output)
    if output.suffix.lower() == ".pdf":
        return output
    return output / f"{normalized_stem(input_pdf)}{MODE_SUFFIXES[mode]}"


def make_layouts(
    input_path: Path,
    output_path: Path,
    *,
    mode: LayoutMode = "2up",
    question_pages: int | None = None,
    margin_mm: float = DEFAULT_MARGIN_MM,
    pattern: str = "*.pdf",
    clip_padding_mm: float = 2.0,
) -> list[LayoutStats]:
    """Process one PDF or all PDFs in a directory."""
    pdfs = iter_pdfs(Path(input_path), pattern=pattern)
    if not pdfs:
        raise FileNotFoundError(f"No PDF files found in: {input_path}")

    output_path = Path(output_path)
    if len(pdfs) > 1 or output_path.suffix.lower() != ".pdf":
        output_path.mkdir(parents=True, exist_ok=True)
    elif output_path.parent:
        output_path.parent.mkdir(parents=True, exist_ok=True)

    stats: list[LayoutStats] = []
    for pdf in pdfs:
        out_pdf = output_path_for(pdf, output_path, mode)
        out_pdf.parent.mkdir(parents=True, exist_ok=True)
        stats.append(
            process_pdf(
                pdf,
                out_pdf,
                mode=mode,
                question_pages=question_pages,
                margin_mm=margin_mm,
                clip_padding_mm=clip_padding_mm,
            )
        )
    return stats


def process_pdf(
    input_pdf: Path,
    output_pdf: Path,
    *,
    mode: LayoutMode,
    question_pages: int | None = None,
    margin_mm: float = DEFAULT_MARGIN_MM,
    clip_padding_mm: float = 2.0,
) -> LayoutStats:
    """Process a single PDF using one layout mode."""
    if mode not in MODE_SUFFIXES:
        raise ValueError(f"Unsupported mode: {mode}")
    if margin_mm < 0:
        raise ValueError("margin_mm must be non-negative")

    margin = mm_to_pt(margin_mm)
    clip_padding = mm_to_pt(clip_padding_mm)

    src = fitz.open(str(input_pdf))
    try:
        page_count = len(src)
        q_count = resolve_question_page_count(page_count, question_pages)
        out = fitz.open()
        warnings: list[str] = []

        if mode == "question-only":
            _write_question_only(src, out, q_count)
        elif mode == "compact":
            _write_compact(src, out, q_count, margin, clip_padding)
        elif mode == "2up":
            _write_2up(src, out, q_count, margin, clip_padding)
        elif mode == "noscale-trim":
            warnings.extend(_write_noscale_trim(src, out, q_count, margin, clip_padding))
        else:
            raise AssertionError("unreachable")

        out.save(str(output_pdf), garbage=4, deflate=True, clean=True)
        output_pages = len(out)
        out.close()
        return LayoutStats(
            input_pdf=input_pdf,
            output_pdf=output_pdf,
            mode=mode,
            source_pages=page_count,
            question_pages=q_count,
            output_pages=output_pages,
            warnings=tuple(warnings),
        )
    finally:
        src.close()


def _write_question_only(src: fitz.Document, out: fitz.Document, q_count: int) -> None:
    if q_count:
        out.insert_pdf(src, from_page=0, to_page=q_count - 1)


def _write_compact(
    src: fitz.Document,
    out: fitz.Document,
    q_count: int,
    margin: float,
    clip_padding: float,
) -> None:
    target = fitz.Rect(margin, margin, A4_WIDTH_PT - margin, A4_HEIGHT_PT - margin)
    for pno in range(q_count):
        page = src[pno]
        clip = content_bbox(page, padding=clip_padding)
        out_page = out.new_page(width=A4_WIDTH_PT, height=A4_HEIGHT_PT)
        out_page.show_pdf_page(target, src, pno, clip=clip, keep_proportion=True)


def _write_2up(
    src: fitz.Document,
    out: fitz.Document,
    q_count: int,
    margin: float,
    clip_padding: float,
) -> None:
    top_rect = fitz.Rect(margin, margin, A4_WIDTH_PT - margin, A4_HEIGHT_PT / 2 - 6)
    bottom_rect = fitz.Rect(margin, A4_HEIGHT_PT / 2 + 6, A4_WIDTH_PT - margin, A4_HEIGHT_PT - margin)

    pno = 0
    while pno < q_count:
        out_page = out.new_page(width=A4_WIDTH_PT, height=A4_HEIGHT_PT)

        clip = content_bbox(src[pno], padding=clip_padding)
        out_page.show_pdf_page(top_rect, src, pno, clip=clip, keep_proportion=True)
        pno += 1

        if pno < q_count:
            clip = content_bbox(src[pno], padding=clip_padding)
            out_page.show_pdf_page(bottom_rect, src, pno, clip=clip, keep_proportion=True)
            out_page.draw_line(
                fitz.Point(margin, A4_HEIGHT_PT / 2),
                fitz.Point(A4_WIDTH_PT - margin, A4_HEIGHT_PT / 2),
                color=(0.7, 0.7, 0.7),
                width=0.5,
            )
            pno += 1


def _write_noscale_trim(
    src: fitz.Document,
    out: fitz.Document,
    q_count: int,
    margin: float,
    clip_padding: float,
) -> list[str]:
    """Place clipped content at original size on A4 pages.

    This mode refuses to scale content. If a clipped content box is too large to
    fit inside the printable A4 area, the original page is inserted unchanged to
    avoid silently cutting exam content.
    """
    warnings: list[str] = []
    max_w = A4_WIDTH_PT - 2 * margin
    max_h = A4_HEIGHT_PT - 2 * margin

    for pno in range(q_count):
        page = src[pno]
        clip = content_bbox(page, padding=clip_padding)
        if clip.width > max_w or clip.height > max_h:
            out.insert_pdf(src, from_page=pno, to_page=pno)
            warnings.append(
                f"page {pno + 1}: content is larger than A4 printable area; kept original page without scaling"
            )
            continue

        out_page = out.new_page(width=A4_WIDTH_PT, height=A4_HEIGHT_PT)
        target = fitz.Rect(margin, margin, margin + clip.width, margin + clip.height)
        out_page.show_pdf_page(target, src, pno, clip=clip, keep_proportion=False)

    return warnings
