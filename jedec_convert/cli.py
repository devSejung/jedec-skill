from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .models import ConvertRequest
from .pipeline import run_convert
from .validate import DEFAULT_SMOKE_TERMS, run_smoke_test, validate_output


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jedec_convert")
    subparsers = parser.add_subparsers(dest="command", required=True)

    convert = subparsers.add_parser("convert", help="Convert JEDEC PDF into markdown/jsonl artifacts.")
    convert.add_argument("--input", required=True, dest="input_pdf")
    convert.add_argument("--doc", required=True)
    convert.add_argument("--generation", required=True)
    convert.add_argument("--revision", required=True)
    convert.add_argument("--backend", default="marker")
    convert.add_argument("--output", required=True, dest="output_dir")

    validate = subparsers.add_parser("validate", help="Validate generated markdown/jsonl artifacts.")
    validate.add_argument("--input", required=True, dest="input_dir")
    validate.add_argument("--report", required=False)
    validate.add_argument("--terms", required=False, default=",".join(DEFAULT_SMOKE_TERMS))

    smoke = subparsers.add_parser("smoke-test", help="Search important JEDEC terms in generated artifacts.")
    smoke.add_argument("--input", required=True, dest="input_dir")
    smoke.add_argument("--terms", required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "convert":
            manifest = run_convert(
                ConvertRequest(
                    input_pdf=Path(args.input_pdf),
                    output_dir=Path(args.output_dir),
                    doc=args.doc,
                    generation=args.generation,
                    revision=args.revision,
                    backend=args.backend,
                )
            )
            print(json.dumps(manifest, indent=2, ensure_ascii=False))
            return 0

        if args.command == "validate":
            terms = _parse_terms(args.terms)
            quality = validate_output(
                Path(args.input_dir),
                report_path=Path(args.report) if args.report else None,
                terms=terms,
            )
            print(json.dumps(quality, indent=2, ensure_ascii=False))
            return 0

        if args.command == "smoke-test":
            results = run_smoke_test(Path(args.input_dir), terms=_parse_terms(args.terms))
            print(json.dumps(results, indent=2, ensure_ascii=False))
            return 0
    except Exception as exc:  # pragma: no cover - CLI guardrail
        print(f"error: {exc}", file=sys.stderr)
        return 1

    parser.error(f"Unsupported command: {args.command}")
    return 2


def _parse_terms(raw: str) -> list[str]:
    return [term.strip() for term in raw.split(",") if term.strip()]
