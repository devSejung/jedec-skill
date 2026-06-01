from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class ConvertRequest:
    input_pdf: Path
    output_dir: Path
    doc: str
    generation: str
    revision: str
    backend: str


@dataclass(slots=True)
class ConvertedPage:
    page_number: int
    text: str


@dataclass(slots=True)
class ConversionArtifacts:
    markdown: str
    pages: list[ConvertedPage]
    image_paths: list[Path] = field(default_factory=list)
    image_map: dict[str, str] = field(default_factory=dict)
    backend_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SectionRecord:
    doc: str
    generation: str
    revision: str
    page_start: int
    page_end: int
    section: str
    title: str
    record_type: str
    text: str
    keywords: list[str]
    extraction_warnings: list[str]


@dataclass(slots=True)
class TableRecord:
    doc: str
    generation: str
    revision: str
    page_start: int
    page_end: int
    section: str
    table_title: str
    table_type: str
    columns: list[str]
    markdown_table: str
    rows: list[dict[str, str]]
    notes: list[str]
    footnotes: list[str]
    source_text: str
    extraction_warnings: list[str]


@dataclass(slots=True)
class FigureRecord:
    doc: str
    generation: str
    revision: str
    page: int
    section: str
    figure_number: str
    caption: str
    image_path: str
    keywords: list[str]
    extraction_warnings: list[str]
