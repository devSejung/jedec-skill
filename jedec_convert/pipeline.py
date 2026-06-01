from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from .backends import MarkerBackend
from .models import ConvertRequest
from .parser import parse_document
from .utils import ensure_dir, write_json, write_jsonl, stable_write_text


def run_convert(request: ConvertRequest) -> dict:
    backend = _build_backend(request.backend)
    ensure_dir(request.output_dir)
    ensure_dir(request.output_dir / "images")

    artifacts = backend.convert(request)
    parsed = parse_document(
        artifacts.markdown,
        doc=request.doc,
        generation=request.generation,
        revision=request.revision,
    )

    clean_md_path = request.output_dir / "clean.md"
    sections_path = request.output_dir / "sections.jsonl"
    tables_path = request.output_dir / "tables.jsonl"
    figures_path = request.output_dir / "figures.jsonl"
    manifest_path = request.output_dir / "manifest.json"

    stable_write_text(clean_md_path, parsed.clean_markdown)
    write_jsonl(sections_path, parsed.sections)
    write_jsonl(tables_path, parsed.tables)
    write_jsonl(figures_path, parsed.figures)

    manifest = {
        "doc": request.doc,
        "generation": request.generation,
        "revision": request.revision,
        "backend": request.backend,
        "input_pdf": str(request.input_pdf),
        "output_dir": str(request.output_dir),
        "pages_detected": parsed.pages,
        "page_count": len(parsed.pages),
        "section_count": len(parsed.sections),
        "table_count": len(parsed.tables),
        "figure_count": len(parsed.figures),
        "image_count": len(list((request.output_dir / "images").glob("*"))),
        "artifacts": {
            "clean_md": clean_md_path.name,
            "sections_jsonl": sections_path.name,
            "tables_jsonl": tables_path.name,
            "figures_jsonl": figures_path.name,
            "manifest_json": manifest_path.name,
            "images_dir": "images",
        },
        "backend_metadata": artifacts.backend_metadata,
        "records_preview": {
            "first_section": asdict(parsed.sections[0]) if parsed.sections else None,
            "first_table": asdict(parsed.tables[0]) if parsed.tables else None,
            "first_figure": asdict(parsed.figures[0]) if parsed.figures else None,
        },
    }
    write_json(manifest_path, manifest)
    return manifest


def _build_backend(name: str):
    normalized = name.strip().lower()
    if normalized == "marker":
        return MarkerBackend()
    raise ValueError(f"Unsupported backend: {name}")
