"""Geometry helpers for locating useful PDF content."""
from __future__ import annotations

import fitz


def union_rects(rects: list[fitz.Rect]) -> fitz.Rect | None:
    """Return the union of rectangles, or None when the list is empty."""
    if not rects:
        return None
    result = fitz.Rect(rects[0])
    for rect in rects[1:]:
        result |= fitz.Rect(rect)
    return result


def expand_rect(rect: fitz.Rect, padding: float, bounds: fitz.Rect | None = None) -> fitz.Rect:
    """Expand a rectangle by padding and optionally clamp it to bounds."""
    out = fitz.Rect(rect.x0 - padding, rect.y0 - padding, rect.x1 + padding, rect.y1 + padding)
    if bounds is not None:
        out &= bounds
    return out


def content_bbox(
    page: fitz.Page,
    *,
    include_text: bool = True,
    include_images: bool = True,
    min_text_width: float = 5.0,
    min_text_height: float = 3.0,
    min_image_width: float = 20.0,
    min_image_height: float = 20.0,
    padding: float = 0.0,
) -> fitz.Rect:
    """Find a best-effort bounding box around real page content.

    Text spans and image placements are used. If nothing can be detected, the
    full page rectangle is returned, which keeps the output safe.
    """
    rects: list[fitz.Rect] = []

    if include_text:
        try:
            text_dict = page.get_text("dict")
            for block in text_dict.get("blocks", []):
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    for span in line.get("spans", []):
                        rect = fitz.Rect(span["bbox"])
                        if rect.width >= min_text_width and rect.height >= min_text_height:
                            rects.append(rect)
        except Exception:
            pass

    if include_images:
        try:
            for image in page.get_images(full=True):
                xref = image[0]
                try:
                    for rect in page.get_image_rects(xref):
                        if rect.width >= min_image_width and rect.height >= min_image_height:
                            rects.append(fitz.Rect(rect))
                except Exception:
                    continue
        except Exception:
            pass

    bbox = union_rects(rects)
    if bbox is None or bbox.is_empty:
        return fitz.Rect(page.rect)
    if padding:
        return expand_rect(bbox, padding, page.rect)
    return bbox & page.rect
