from __future__ import annotations

import re
from dataclasses import dataclass

from .models import FigureRecord, SectionRecord, TableRecord
from .utils import clean_line, collect_keywords, is_header_footer_noise

PAGE_MARKER_RE = re.compile(r"^\{(?P<page>\d+)\}-{10,}\s*$")
HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})\s+(?P<body>.+?)\s*$")
SECTION_RE = re.compile(r"^(?P<section>\d+(?:\.\d+)*)\s+(?P<title>.+)$")
TABLE_TITLE_RE = re.compile(r"^Table\s+(?P<number>\d+[A-Za-z-]*)\s+[—-]\s+(?P<title>.+)$", re.IGNORECASE)
FIGURE_TITLE_RE = re.compile(r"^Figure\s+(?P<number>\d+[A-Za-z-]*)\s+[—-]\s+(?P<title>.+)$", re.IGNORECASE)
IMAGE_RE = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<path>[^)]+)\)")
SPAN_TAG_RE = re.compile(r"</?span[^>]*>")
ANCHOR_TAG_RE = re.compile(r"</?a[^>]*>")
HTML_TAG_RE = re.compile(r"<[^>]+>")


@dataclass(slots=True)
class ParsedDocument:
    clean_markdown: str
    sections: list[SectionRecord]
    tables: list[TableRecord]
    figures: list[FigureRecord]
    pages: list[int]


@dataclass(slots=True)
class _Line:
    page: int
    raw: str
    clean: str


def parse_document(markdown: str, *, doc: str, generation: str, revision: str) -> ParsedDocument:
    lines = _prepare_lines(markdown)
    sections = _extract_sections(lines, doc=doc, generation=generation, revision=revision)
    tables = _extract_tables(lines, doc=doc, generation=generation, revision=revision)
    figures = _extract_figures(lines, doc=doc, generation=generation, revision=revision)
    clean_markdown = _render_clean_markdown(lines, doc=doc, generation=generation, revision=revision)
    pages = sorted({line.page for line in lines})
    return ParsedDocument(
        clean_markdown=clean_markdown,
        sections=sections,
        tables=tables,
        figures=figures,
        pages=pages,
    )


def _prepare_lines(markdown: str) -> list[_Line]:
    prepared: list[_Line] = []
    page = 1
    for raw in markdown.splitlines():
        marker_match = PAGE_MARKER_RE.match(raw.strip())
        if marker_match:
            page = int(marker_match.group("page")) + 1
            continue
        clean = clean_line(raw)
        if not clean:
            continue
        if is_header_footer_noise(clean):
            continue
        prepared.append(_Line(page=page, raw=raw.rstrip(), clean=clean))
    return prepared


def _extract_sections(lines: list[_Line], *, doc: str, generation: str, revision: str) -> list[SectionRecord]:
    raw_sections: list[SectionRecord] = []
    current: SectionRecord | None = None
    buffer: list[str] = []

    def finalize() -> None:
        nonlocal current, buffer
        if current is None:
            return
        current.text = "\n".join(buffer).strip()
        current.keywords = collect_keywords(current.title, current.text)
        raw_sections.append(current)
        current = None
        buffer = []

    for line in lines:
        heading = _extract_heading(line.clean)
        if heading:
            section_number, title = heading
            if current and current.section == section_number:
                current.page_end = line.page
                continue
            finalize()
            current = SectionRecord(
                doc=doc,
                generation=generation,
                revision=revision,
                page_start=line.page,
                page_end=line.page,
                section=section_number,
                title=title,
                record_type="section",
                text="",
                keywords=[],
                extraction_warnings=[],
            )
            continue

        if current is not None:
            current.page_end = line.page
            buffer.append(line.raw.rstrip())

    finalize()
    sections: list[SectionRecord] = []
    for section in raw_sections:
        if sections and _same_section_continued(sections[-1], section):
            sections[-1].page_end = max(sections[-1].page_end, section.page_end)
            merged_text = "\n".join(part for part in [sections[-1].text, section.text] if part).strip()
            sections[-1].text = merged_text
            sections[-1].keywords = collect_keywords(sections[-1].title, merged_text)
            continue
        if not section.text and _likely_container_section(section.section, raw_sections):
            continue
        sections.append(section)
    return sections


def _extract_tables(lines: list[_Line], *, doc: str, generation: str, revision: str) -> list[TableRecord]:
    tables: list[TableRecord] = []
    current_section = ""
    index = 0

    while index < len(lines):
        line = lines[index]
        heading = _extract_heading(line.clean)
        if heading:
            current_section = heading[0]

        if line.raw.strip().startswith("|") and line.raw.strip().endswith("|"):
            index += 1
            continue

        table_title = _extract_table_title(line.clean)
        if not table_title:
            index += 1
            continue

        number, title = table_title
        page_start = line.page
        page_end = line.page
        buffer: list[str] = []
        notes: list[str] = []
        footnotes: list[str] = []
        index += 1

        while index < len(lines):
            candidate = lines[index]
            candidate_heading = _extract_heading(candidate.clean)
            if candidate_heading:
                break
            if _extract_table_title(candidate.clean) or _extract_figure_title(candidate.clean):
                break
            if candidate.clean.startswith("|") and candidate.clean.endswith("|"):
                buffer.append(candidate.raw.rstrip())
                page_end = candidate.page
                index += 1
                continue
            if buffer and candidate.clean.startswith(("NOTE", "Note")):
                notes.append(candidate.clean)
                page_end = candidate.page
                index += 1
                continue
            if buffer and _looks_like_footnote(candidate.clean):
                footnotes.append(candidate.clean)
                page_end = candidate.page
                index += 1
                continue
            if buffer:
                break
            index += 1

        markdown_table = "\n".join(buffer).strip()
        columns, rows, warnings, inline_notes = _parse_markdown_table(markdown_table)
        if not markdown_table:
            warnings.append("table body missing")
        notes.extend(note for note in inline_notes if note not in notes)
        tables.append(
            TableRecord(
                doc=doc,
                generation=generation,
                revision=revision,
                page_start=page_start,
                page_end=page_end,
                section=current_section,
                table_title=title,
                table_type=_classify_table_type(title, markdown_table),
                columns=columns,
                markdown_table=markdown_table,
                rows=rows,
                notes=notes,
                footnotes=footnotes,
                source_text=markdown_table,
                extraction_warnings=sorted(set(warnings)),
            )
        )
    return tables


def _extract_figures(lines: list[_Line], *, doc: str, generation: str, revision: str) -> list[FigureRecord]:
    figures: list[FigureRecord] = []
    current_section = ""
    last_figure: tuple[str, str, int] | None = None

    for index, line in enumerate(lines):
        heading = _extract_heading(line.clean)
        if heading:
            current_section = heading[0]

        figure_title = _extract_figure_title(line.clean)
        if figure_title:
            last_figure = (figure_title[0], figure_title[1], line.page)
            continue

        image_match = IMAGE_RE.search(line.raw)
        if not image_match:
            continue

        image_path = image_match.group("path").strip()
        if "_Picture_" in image_path and last_figure is None:
            continue

        figure_number = ""
        caption = ""
        warnings: list[str] = []
        keywords_source = ""
        if last_figure and abs(line.page - last_figure[2]) <= 1:
            figure_number, caption, _ = last_figure
            keywords_source = caption
        else:
            prev_text = lines[index - 1].clean if index > 0 else ""
            next_text = lines[index + 1].clean if index + 1 < len(lines) else ""
            nearby = " ".join(part for part in [prev_text, next_text] if part)
            if "_Figure_" not in image_path and "Figure" not in nearby:
                continue
            figure_number = ""
            caption = _derive_caption_from_nearby(prev_text, next_text)
            warnings.append("missing explicit figure caption")
            keywords_source = nearby

        if not _acceptable_figure_caption(caption):
            last_figure = None
            continue

        figures.append(
            FigureRecord(
                doc=doc,
                generation=generation,
                revision=revision,
                page=line.page,
                section=current_section,
                figure_number=figure_number,
                caption=caption,
                image_path=image_path,
                keywords=collect_keywords(keywords_source),
                extraction_warnings=warnings,
            )
        )
        last_figure = None

    deduped: list[FigureRecord] = []
    seen: set[tuple[int, str, str]] = set()
    for figure in figures:
        key = (figure.page, figure.image_path, figure.caption)
        if key in seen:
            continue
        seen.add(key)
        deduped.append(figure)
    return deduped


def _render_clean_markdown(lines: list[_Line], *, doc: str, generation: str, revision: str) -> str:
    output: list[str] = [f"<!-- doc: {doc} -->", f"<!-- generation: {generation} -->", f"<!-- revision: {revision} -->", ""]
    current_page: int | None = None
    current_section: str | None = None

    for line in lines:
        if current_page != line.page:
            if output and output[-1] != "":
                output.append("")
            output.append(f"<!-- page: {line.page} -->")
            current_page = line.page

        heading = _extract_heading(line.clean)
        if heading:
            section_number, title = heading
            if current_section != section_number:
                output.append(f"<!-- section: {section_number} -->")
                current_section = section_number
            output.append(f"## {section_number} {title}")
            continue

        output.append(line.raw.rstrip())

    return "\n".join(output).strip() + "\n"


def _extract_heading(text: str) -> tuple[str, str] | None:
    heading_match = HEADING_RE.match(text)
    if not heading_match:
        return None
    body = _normalize_inline_markup(heading_match.group("body"))
    section_match = SECTION_RE.match(body)
    if not section_match:
        return None
    title = section_match.group("title").strip()
    if _looks_like_toc_title(title):
        return None
    return section_match.group("section"), title


def _extract_table_title(text: str) -> tuple[str, str] | None:
    normalized = _normalize_inline_markup(text)
    match = TABLE_TITLE_RE.match(normalized)
    if not match:
        return None
    return match.group("number").strip(), match.group("title").strip()


def _extract_figure_title(text: str) -> tuple[str, str] | None:
    normalized = _normalize_inline_markup(text)
    match = FIGURE_TITLE_RE.match(normalized)
    if not match:
        return None
    return match.group("number").strip(), match.group("title").strip()


def _normalize_inline_markup(text: str) -> str:
    value = SPAN_TAG_RE.sub("", text)
    value = ANCHOR_TAG_RE.sub("", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"^\s*#{1,6}\s*", "", value)
    value = value.replace("**", "").replace("__", "")
    value = value.replace("*", "").replace("`", "")
    value = HTML_TAG_RE.sub("", value)
    value = clean_line(value)
    return value


def _parse_markdown_table(markdown_table: str) -> tuple[list[str], list[dict[str, str]], list[str], list[str]]:
    warnings: list[str] = []
    inline_notes: list[str] = []
    pipe_lines = [line.strip() for line in markdown_table.splitlines() if line.strip().startswith("|") and line.strip().endswith("|")]
    if len(pipe_lines) < 2:
        return [], [], ["table markdown is incomplete"] if markdown_table else [], []

    matrix = [[_normalize_table_cell(cell) for cell in line.strip("|").split("|")] for line in pipe_lines]
    if len(matrix) < 2:
        return [], [], ["table markdown is incomplete"], []

    header_rows, data_rows = _split_table_header_and_body(matrix[0], matrix[2:])
    header = _merge_table_headers(header_rows)
    header, data_rows = _drop_empty_table_columns(header, data_rows)

    rows: list[dict[str, str]] = []
    for cells in data_rows:
        normalized_cells = cells[:]
        if len(normalized_cells) < len(header):
            normalized_cells.extend([""] * (len(header) - len(normalized_cells)))
            warnings.append("row/column mismatch")
        elif len(normalized_cells) > len(header):
            normalized_cells = normalized_cells[: len(header)]
            warnings.append("row/column mismatch")

        if _is_table_note_row(normalized_cells):
            inline_notes.append(_table_note_text(normalized_cells))
            continue
        if _is_table_noise_row(normalized_cells):
            warnings.append("dropped noisy table row")
            continue

        if rows and _is_continuation_table_row(normalized_cells):
            _merge_continuation_row(rows[-1], header, normalized_cells)
            continue

        row = {header[i]: normalized_cells[i] for i in range(len(header))}
        if not any(value.strip() for value in row.values()):
            continue
        rows.append(row)

    if any(not column for column in header):
        for index, column in enumerate(header):
            if not column:
                header[index] = f"col_{index + 1}"
        warnings.append("blank column header")
    if len(header_rows) > 1:
        warnings.append("merged multi-row header")
    return header, rows, sorted(set(warnings)), inline_notes


def _classify_table_type(title: str, body: str) -> str:
    title_l = title.lower()
    body_l = body.lower()
    if "timing" in title_l:
        return "timing"
    if "mode register" in title_l or re.search(r"\bmr\d+\b", title_l):
        return "mode_register"
    if "truth table" in title_l:
        return "truth_table"
    if "command" in title_l:
        return "command"
    if "electrical" in title_l:
        return "electrical"
    if "feature" in title_l:
        return "feature"
    if "timing" in body_l:
        return "timing"
    return "unknown"


def _split_table_header_and_body(
    first_header_row: list[str], candidate_rows: list[list[str]]
) -> tuple[list[list[str]], list[list[str]]]:
    header_rows = [first_header_row]
    body_start = 0
    for index, row in enumerate(candidate_rows):
        if _is_probable_body_row(row, index=index, header_rows=header_rows):
            body_start = index
            break
        header_rows.append(row)
    else:
        body_start = len(candidate_rows)
    return header_rows, candidate_rows[body_start:]


def _is_probable_body_row(row: list[str], *, index: int, header_rows: list[list[str]]) -> bool:
    nonempty = [cell for cell in row if cell.strip()]
    if not nonempty:
        return False

    joined = " ".join(nonempty)
    lowered = joined.lower()
    first = next((cell for cell in row if cell.strip()), "")
    first_lower = first.lower()
    tail = [cell.strip().lower() for cell in row[2:] if cell.strip()]

    if len(row) > 2 and not row[0].strip() and not row[1].strip():
        if any("data rate" in cell for cell in tail) or "notes" in tail:
            return False
        if tail and all(cell in {"s", "-", "h", "b", "l"} or re.fullmatch(r"\d+", cell) for cell in tail):
            return False

    if "note" in first_lower or "< legend >" in lowered or "legend" == first_lower:
        return True
    if first.startswith("#") or re.match(r"^\d", first):
        return True
    if any(token in lowered for token in [" yes ", " no ", " n/a ", " parity ", " rdqs", " dm ", " dbi "]):
        return True
    if len(row) > 1 and row[1].strip().lower() in {"enable", "disable", "yes", "no", "input", "output", "i/o", "gnd", "supply", "reference"}:
        return True
    if re.search(r"\b(?:ba\d|r\d|c\d|\d+gb|\d+mbps|\d+-bit)\b", lowered):
        return True
    if row[0].strip() and not _looks_like_header_label(row[0]) and any(cell.strip() for cell in row[1:]):
        return True
    row_labels = " ".join(cell for cell in row[:2] if cell.strip()).lower()
    if any(
        token in row_labels
        for token in [
            "total density",
            "bank address",
            "row addresses",
            "column addresses",
            "configuration",
            "number of",
            "array",
            "native burst length",
            "burst starting",
            "density",
        ]
    ) and sum(_cell_looks_data_like(cell) for cell in row[2:]) >= 3:
        return True

    if index == 0:
        headerish = [
            "pin",
            "name",
            "write",
            "read",
            "enable",
            "disable",
            "status",
            "note",
            "data rate",
            "memory",
            "density",
            "grade",
            "function",
            "link protection",
            "rdqs",
            "dbi",
        ]
        if any(token in lowered for token in headerish):
            return False

    if len(header_rows) >= 3 and sum(len(cell) > 24 for cell in nonempty) >= 2:
        return True
    return False


def _merge_table_headers(header_rows: list[list[str]]) -> list[str]:
    width = max((len(row) for row in header_rows), default=0)
    merged: list[str] = []
    for col_index in range(width):
        parts: list[str] = []
        for row in header_rows:
            value = row[col_index].strip() if col_index < len(row) else ""
            if not value:
                continue
            if value in parts:
                continue
            if parts and (value in parts[-1] or parts[-1] in value):
                parts[-1] = value if len(value) > len(parts[-1]) else parts[-1]
                continue
            parts.append(value)
        merged.append(" | ".join(parts))
    return [_normalize_merged_header(column) for column in merged]


def _normalize_merged_header(value: str) -> str:
    value = value.replace(" | | ", " | ")
    value = re.sub(r"\s*\|\s*", " | ", value.strip())
    value = re.sub(r"(?:^|\s\|\s)([A-Za-z])(?:\s\|\s|$)", " ", value)
    return clean_line(value)


def _drop_empty_table_columns(header: list[str], rows: list[list[str]]) -> tuple[list[str], list[list[str]]]:
    keep_indexes = [
        index
        for index, column in enumerate(header)
        if column.strip() or any(index < len(row) and row[index].strip() for row in rows)
    ]
    if len(keep_indexes) == len(header):
        return header, rows
    filtered_header = [header[index] for index in keep_indexes]
    filtered_rows = [[row[index] if index < len(row) else "" for index in keep_indexes] for row in rows]
    return filtered_header, filtered_rows


def _is_table_note_row(cells: list[str]) -> bool:
    nonempty = [cell for cell in cells if cell.strip()]
    if not nonempty:
        return False
    first = nonempty[0]
    joined = " ".join(nonempty).lower()
    return first.startswith("NOTE") or "< legend >" in joined or joined.startswith("legend")


def _table_note_text(cells: list[str]) -> str:
    parts = [cell for cell in cells if cell.strip()]
    return clean_line(" ".join(parts))


def _is_table_noise_row(cells: list[str]) -> bool:
    nonempty = [cell for cell in cells if cell.strip()]
    if not nonempty:
        return True
    joined = " ".join(nonempty)
    if re.fullmatch(r"(?:[A-Za-z](?:<br>| )){1,12}", joined):
        return True
    short_fragments = 0
    for cell in nonempty:
        normalized = cell.replace("<br>", " ").strip()
        if len(normalized) <= 3 and re.fullmatch(r"[A-Za-z-]+", normalized):
            short_fragments += 1
    return short_fragments >= max(2, len(nonempty) - 1)


def _cell_looks_data_like(cell: str) -> bool:
    normalized = cell.replace("<br>", " ").strip()
    if not normalized:
        return False
    if re.search(r"\d", normalized):
        return True
    if re.search(r"\b(?:ba\d|r\d|c\d|dm|dbi|rdqs|n/a|supported|enable|disable)\b", normalized.lower()):
        return True
    return False


def _is_continuation_table_row(cells: list[str]) -> bool:
    if not cells or cells[0].strip():
        return False
    return any(cell.strip() for cell in cells[1:])


def _merge_continuation_row(previous_row: dict[str, str], header: list[str], cells: list[str]) -> None:
    for index in range(1, min(len(header), len(cells))):
        value = cells[index].strip()
        if not value:
            continue
        key = header[index]
        existing = previous_row.get(key, "")
        previous_row[key] = f"{existing}<br>{value}".strip("<br>") if existing else value


def _looks_like_header_label(cell: str) -> bool:
    lowered = cell.replace("<br>", " ").strip().lower()
    return any(
        token in lowered
        for token in [
            "parameter",
            "pin",
            "speed",
            "status",
            "memory",
            "density",
            "data rate",
            "frequency",
            "function",
            "grade",
            "mode",
            "symbol",
            "description",
            "comment",
            "value",
            "unit",
            "type",
            "note",
        ]
    )


def _looks_like_footnote(text: str) -> bool:
    return bool(re.match(r"^(?:\*+|\[\d+\]|\(\d+\)|[a-z]\))\s+\S+", text))


def _derive_caption_from_nearby(prev_text: str, next_text: str) -> str:
    for candidate in [prev_text, next_text]:
        normalized = _normalize_inline_markup(candidate)
        if not normalized:
            continue
        if normalized.startswith("Figure "):
            parsed = _extract_figure_title(normalized)
            if parsed:
                return parsed[1]
        if len(normalized) <= 120 and not normalized.startswith("|"):
            return normalized
    return ""


def _looks_like_toc_title(title: str) -> bool:
    lowered = title.lower()
    if lowered == "table of contents":
        return True
    if " has " in lowered and " bits" in lowered:
        return True
    if re.search(r"\d{1,3}$", title) and not any(ch.isalpha() for ch in title.split()[-1]):
        return True
    return False


def _normalize_table_cell(cell: str) -> str:
    value = cell.strip()
    value = re.sub(r"(?:^|<br>)([A-Za-z])<br>(?=(?:[A-Za-z]<br>){0,6}(?:\d|[A-Za-z][a-z]|\(|-|\"|NOTE|Data|Read|Write|Enable|Disable))", "<br>", value)
    value = re.sub(r"^(?:[A-Za-z]<br>){2,}", "", value)
    value = re.sub(r"<br>(?:[A-Za-z]<br>){2,}", "<br>", value)
    value = re.sub(r"^(?:[A-Za-z]<br>)+(?=\d)", "", value)
    value = clean_line(value)
    return value


def _same_section_continued(left: SectionRecord, right: SectionRecord) -> bool:
    return left.section == right.section and left.title.replace("(cont'd)", "").strip() == right.title.replace("(cont'd)", "").strip()


def _likely_container_section(section_number: str, sections: list[SectionRecord]) -> bool:
    prefix = f"{section_number}."
    return any(candidate.section.startswith(prefix) for candidate in sections)


def _acceptable_figure_caption(caption: str) -> bool:
    normalized = clean_line(caption)
    if not normalized:
        return False
    if normalized.startswith("NOTE"):
        return False
    if SECTION_RE.match(normalized):
        return False
    if len(normalized) < 8:
        return False
    return True
