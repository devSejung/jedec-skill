from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .utils import load_json, load_jsonl, write_json, stable_write_text

DEFAULT_SMOKE_TERMS = [
    "tRFC",
    "tRCD",
    "tRP",
    "tRAS",
    "tFAW",
    "tCK",
    "MR13",
    "MR14",
    "MRW",
    "MRR",
    "MPC",
    "WCK",
    "ODT",
    "DBI",
    "Refresh",
    "Read",
    "Write",
    "Command",
]

REQUIRED_FILES = ["clean.md", "sections.jsonl", "tables.jsonl", "figures.jsonl", "manifest.json"]
SECTION_REQUIRED_FIELDS = [
    "doc",
    "generation",
    "revision",
    "page_start",
    "page_end",
    "section",
    "title",
    "record_type",
    "text",
    "keywords",
    "extraction_warnings",
]
TABLE_REQUIRED_FIELDS = [
    "doc",
    "generation",
    "revision",
    "page_start",
    "page_end",
    "section",
    "table_title",
    "table_type",
    "columns",
    "markdown_table",
    "rows",
    "notes",
    "footnotes",
    "source_text",
    "extraction_warnings",
]
FIGURE_REQUIRED_FIELDS = [
    "doc",
    "generation",
    "revision",
    "page",
    "section",
    "figure_number",
    "caption",
    "image_path",
    "keywords",
    "extraction_warnings",
]


def validate_output(input_dir: Path, report_path: Path | None = None, terms: list[str] | None = None) -> dict[str, Any]:
    missing_files = [name for name in REQUIRED_FILES if not (input_dir / name).exists()]
    if missing_files:
        raise FileNotFoundError(f"Missing required files in {input_dir}: {', '.join(missing_files)}")

    manifest = load_json(input_dir / "manifest.json")
    clean_md = (input_dir / "clean.md").read_text(encoding="utf-8")
    sections = load_jsonl(input_dir / "sections.jsonl")
    tables = load_jsonl(input_dir / "tables.jsonl")
    figures = load_jsonl(input_dir / "figures.jsonl")

    quality = {
        "summary": _build_summary(input_dir),
        "manifest": manifest,
        "jsonl_validity": {
            "sections_jsonl": True,
            "tables_jsonl": True,
            "figures_jsonl": True,
        },
        "required_fields": {
            "sections_missing": _missing_fields(sections, SECTION_REQUIRED_FIELDS),
            "tables_missing": _missing_fields(tables, TABLE_REQUIRED_FIELDS),
            "figures_missing": _missing_fields(figures, FIGURE_REQUIRED_FIELDS),
        },
        "page_metadata": _page_metadata(manifest, sections, tables, figures),
        "sections": _section_metrics(sections),
        "tables": _table_metrics(tables),
        "figures": _figure_metrics(input_dir, figures),
        "keyword_smoke_test": run_smoke_test(input_dir, terms=terms or DEFAULT_SMOKE_TERMS),
    }

    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        stable_write_text(report_path, render_report(quality, input_dir))
        stem = report_path.stem
        base = stem[:-18] if stem.endswith("_conversion_report") else stem.replace("_report", "")
        quality_path = report_path.with_name(f"{base}_quality.json")
        write_json(quality_path, quality)

    return quality


def run_smoke_test(input_dir: Path, terms: list[str]) -> dict[str, Any]:
    clean_md = (input_dir / "clean.md").read_text(encoding="utf-8")
    sections = load_jsonl(input_dir / "sections.jsonl")
    tables = load_jsonl(input_dir / "tables.jsonl")
    figures = load_jsonl(input_dir / "figures.jsonl")

    results = []
    for term in terms:
        section_hits = _count_record_hits(sections, term, ["title", "text"])
        table_hits = _count_record_hits(tables, term, ["table_title", "markdown_table", "source_text"])
        figure_hits = _count_record_hits(figures, term, ["caption"])
        clean_hits = clean_md.count(term)
        examples = []
        examples.extend(_example_locations(sections, term, "section"))
        examples.extend(_example_locations(tables, term, "table"))
        examples.extend(_example_locations(figures, term, "figure"))
        results.append(
            {
                "term": term,
                "clean_md": clean_hits,
                "sections_jsonl": section_hits,
                "tables_jsonl": table_hits,
                "figures_jsonl": figure_hits,
                "example_locations": examples[:5],
                "status": "OK" if clean_hits or section_hits or table_hits or figure_hits else "SUSPICIOUS",
            }
        )
    return {"terms": results}


def render_report(quality: dict[str, Any], input_dir: Path) -> str:
    manifest = quality["manifest"]
    doc = manifest.get("doc", "unknown")
    generation = manifest.get("generation", "unknown")
    keyword_rows = quality["keyword_smoke_test"]["terms"]
    warnings = _collect_warnings(quality)

    lines = [
        f"# JEDEC Conversion Report: {doc} / {generation}",
        "",
        "## Summary",
        "",
        f"- Output directory: {input_dir}",
        f"- Clean Markdown: {'OK' if quality['summary']['clean_md'] else 'MISSING'}",
        f"- Sections JSONL: {'OK' if quality['summary']['sections_jsonl'] else 'MISSING'}",
        f"- Tables JSONL: {'OK' if quality['summary']['tables_jsonl'] else 'MISSING'}",
        f"- Figures JSONL: {'OK' if quality['summary']['figures_jsonl'] else 'MISSING'}",
        f"- Images: {'OK' if quality['figures']['image_file_count'] >= quality['figures']['figure_count'] else 'CHECK'}",
        "",
        "## Page Metadata",
        "",
        f"- Pages detected: {quality['page_metadata']['pages_detected']}",
        f"- First page number: {quality['page_metadata']['first_page_number']}",
        f"- Last page number: {quality['page_metadata']['last_page_number']}",
        f"- Records missing page info: {quality['page_metadata']['records_missing_page_info']}",
        "",
        "## Sections",
        "",
        f"- Sections extracted: {quality['sections']['section_count']}",
        f"- Top-level sections: {quality['sections']['top_level_section_count']}",
        f"- Subsections: {quality['sections']['subsection_count']}",
        f"- Empty sections: {quality['sections']['empty_sections']}",
        f"- Suspicious headings: {quality['sections']['suspicious_titles']}",
        "",
        "## Tables",
        "",
        f"- Tables extracted: {quality['tables']['table_count']}",
        f"- Timing tables: {quality['tables']['timing_tables']}",
        f"- Mode register tables: {quality['tables']['mode_register_tables']}",
        f"- Command/truth tables: {quality['tables']['command_or_truth_tables']}",
        f"- Tables with warnings: {quality['tables']['tables_with_warnings']}",
        "",
        "## Figures",
        "",
        f"- Figures extracted: {quality['figures']['figure_count']}",
        f"- Image files: {quality['figures']['image_file_count']}",
        f"- Broken image links: {quality['figures']['broken_image_references']}",
        f"- Figures with missing caption: {quality['figures']['missing_caption']}",
        "",
        "## Keyword Smoke Test",
        "",
        "| Term | clean.md | sections.jsonl | tables.jsonl | Status |",
        "|---|---:|---:|---:|---|",
    ]

    for row in keyword_rows:
        lines.append(
            f"| {row['term']} | {row['clean_md']} | {row['sections_jsonl']} | {row['tables_jsonl']} | {row['status']} |"
        )

    lines.extend(["", "## Warnings", ""])
    if warnings:
        lines.extend([f"- {warning}" for warning in warnings])
    else:
        lines.append("- None")
    lines.append("")
    return "\n".join(lines)


def _build_summary(input_dir: Path) -> dict[str, bool]:
    return {name.replace(".", "_"): (input_dir / name).exists() for name in REQUIRED_FILES}


def _missing_fields(records: list[dict], required_fields: list[str]) -> list[dict[str, Any]]:
    issues = []
    for index, record in enumerate(records):
        missing = [field for field in required_fields if field not in record]
        if missing:
            issues.append({"index": index, "missing_fields": missing})
    return issues


def _page_metadata(manifest: dict[str, Any], sections: list[dict], tables: list[dict], figures: list[dict]) -> dict[str, Any]:
    pages_detected = manifest.get("pages_detected", [])
    missing = 0
    for record in sections + tables:
        if "page_start" not in record or "page_end" not in record:
            missing += 1
    for record in figures:
        if "page" not in record:
            missing += 1
    return {
        "pages_detected": len(pages_detected),
        "first_page_number": pages_detected[0] if pages_detected else None,
        "last_page_number": pages_detected[-1] if pages_detected else None,
        "records_missing_page_info": missing,
    }


def _section_metrics(sections: list[dict]) -> dict[str, Any]:
    top_level = sum(1 for row in sections if "." not in str(row.get("section", "")))
    empty = sum(1 for row in sections if not str(row.get("text", "")).strip())
    suspicious = sum(1 for row in sections if len(str(row.get("title", "")).strip()) < 3)
    return {
        "section_count": len(sections),
        "top_level_section_count": top_level,
        "subsection_count": len(sections) - top_level,
        "empty_sections": empty,
        "suspicious_titles": suspicious,
    }


def _table_metrics(tables: list[dict]) -> dict[str, Any]:
    return {
        "table_count": len(tables),
        "timing_tables": sum(1 for row in tables if row.get("table_type") == "timing"),
        "mode_register_tables": sum(1 for row in tables if row.get("table_type") == "mode_register"),
        "command_or_truth_tables": sum(1 for row in tables if row.get("table_type") in {"command", "truth_table"}),
        "tables_with_zero_columns": sum(1 for row in tables if not row.get("columns")),
        "tables_with_zero_rows_and_empty_markdown": sum(
            1 for row in tables if not row.get("rows") and not str(row.get("markdown_table", "")).strip()
        ),
        "tables_with_warnings": sum(1 for row in tables if row.get("extraction_warnings")),
    }


def _figure_metrics(input_dir: Path, figures: list[dict]) -> dict[str, Any]:
    image_dir = input_dir / "images"
    image_files = [path for path in image_dir.iterdir() if path.is_file()] if image_dir.exists() else []
    broken = 0
    for row in figures:
        image_path = input_dir / row.get("image_path", "")
        if not image_path.exists():
            broken += 1
    return {
        "figure_count": len(figures),
        "image_file_count": len(image_files),
        "broken_image_references": broken,
        "missing_caption": sum(1 for row in figures if not str(row.get("caption", "")).strip()),
    }


def _count_record_hits(records: list[dict], term: str, fields: list[str]) -> int:
    count = 0
    for row in records:
        haystack = "\n".join(str(row.get(field, "")) for field in fields)
        count += haystack.count(term)
    return count


def _example_locations(records: list[dict], term: str, kind: str) -> list[str]:
    locations = []
    for row in records:
        haystack = json.dumps(row, ensure_ascii=False)
        if term not in haystack:
            continue
        if kind == "section":
            locations.append(f"section {row.get('section')} p{row.get('page_start')}")
        elif kind == "table":
            locations.append(f"table {row.get('table_title', 'untitled')} p{row.get('page_start')}")
        else:
            locations.append(f"figure {row.get('figure_number', '')} p{row.get('page')}")
        if len(locations) >= 2:
            break
    return locations


def _collect_warnings(quality: dict[str, Any]) -> list[str]:
    warnings: list[str] = []
    if quality["required_fields"]["sections_missing"]:
        warnings.append("Some section records are missing required fields.")
    if quality["required_fields"]["tables_missing"]:
        warnings.append("Some table records are missing required fields.")
    if quality["required_fields"]["figures_missing"]:
        warnings.append("Some figure records are missing required fields.")
    if quality["tables"]["tables_with_warnings"]:
        warnings.append(f"{quality['tables']['tables_with_warnings']} tables have extraction warnings.")
    if quality["figures"]["broken_image_references"]:
        warnings.append(f"{quality['figures']['broken_image_references']} figure image links are broken.")
    suspicious_terms = [row["term"] for row in quality["keyword_smoke_test"]["terms"] if row["status"] != "OK"]
    if suspicious_terms:
        warnings.append(f"Keyword smoke test has zero-hit terms: {', '.join(suspicious_terms)}.")
    return warnings
