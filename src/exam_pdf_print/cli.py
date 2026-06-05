"""Command line interface for exam-pdf-print."""
from __future__ import annotations

import argparse
from pathlib import Path

from .layouts import LayoutMode, make_layouts

MODES = ("question-only", "compact", "2up", "noscale-trim")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="exam-pdf-print",
        description="Extract question pages from exam PDFs and generate compact A4 printable PDFs.",
    )
    sub = parser.add_subparsers(dest="command")

    make = sub.add_parser("make", help="process one PDF file or a directory of PDF files")
    make.add_argument("input", type=Path, help="input PDF file or directory")
    make.add_argument("output", type=Path, help="output PDF file or directory")
    make.add_argument(
        "--mode",
        choices=MODES,
        default="2up",
        help="output mode: question-only, compact, 2up, or noscale-trim",
    )
    make.add_argument(
        "--question-pages",
        type=int,
        default=None,
        help="explicit number of front pages to keep; default uses the built-in heuristic",
    )
    make.add_argument(
        "--margin-mm",
        type=float,
        default=8.0,
        help="A4 margin in millimeters",
    )
    make.add_argument(
        "--clip-padding-mm",
        type=float,
        default=2.0,
        help="extra padding around detected content before fitting it into output pages",
    )
    make.add_argument(
        "--pattern",
        default="*.pdf",
        help="file glob used when input is a directory",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 2

    if args.command == "make":
        try:
            stats = make_layouts(
                args.input,
                args.output,
                mode=args.mode,  # type: ignore[arg-type]
                question_pages=args.question_pages,
                margin_mm=args.margin_mm,
                pattern=args.pattern,
                clip_padding_mm=args.clip_padding_mm,
            )
        except Exception as exc:
            parser.exit(1, f"error: {exc}\n")

        for item in stats:
            print(
                f"{item.input_pdf.name}: {item.question_pages}/{item.source_pages} question pages "
                f"-> {item.output_pages} output pages [{item.mode}] => {item.output_pdf}"
            )
            for warning in item.warnings:
                print(f"  warning: {warning}")
        return 0

    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
