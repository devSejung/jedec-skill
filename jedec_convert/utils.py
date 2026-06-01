from __future__ import annotations

import json
import re
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Iterable, Iterator, TypeVar

T = TypeVar("T")

JEDEC_KEYWORD_PATTERN = re.compile(
    r"\b(?:tRFC|tRCD|tRP|tRAS|tFAW|tCK|MR13|MR14|MRW|MRR|MPC|WCK|CK|CA|DQS|DQ|ODT|DBI|ZQ|VDDQ?|Refresh|Read|Write|Command)\b"
)


def ensure_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def stable_write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_jsonl(path: Path, records: Iterable[object]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            payload = asdict(record) if is_dataclass(record) else record
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=False) + "\n")


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path} line {line_no}: invalid JSON: {exc}") from exc
    return rows


def slugify(text: str) -> str:
    value = re.sub(r"[^A-Za-z0-9]+", "_", text.strip())
    value = value.strip("_")
    return value.lower() or "item"


def clean_line(line: str) -> str:
    line = line.replace("\u00a0", " ")
    return re.sub(r"[ \t]+", " ", line).strip()


def iter_nonempty(lines: Iterable[str]) -> Iterator[str]:
    for line in lines:
        stripped = clean_line(line)
        if stripped:
            yield stripped


def collect_keywords(*parts: str) -> list[str]:
    seen: set[str] = set()
    for part in parts:
        for match in JEDEC_KEYWORD_PATTERN.findall(part or ""):
            seen.add(match)
    return sorted(seen)


def is_header_footer_noise(line: str) -> bool:
    lowered = clean_line(line).lower()
    if not lowered:
        return False
    patterns = (
        "jedec standard no.",
        "downloaded by",
        "please! don't violate the law!",
        "copyright",
        "page ",
        "published by jedec",
        "solid state technology association",
        "samsung semiconductor",
    )
    return any(token in lowered for token in patterns)


def parse_page_marker_block(markdown: str) -> list[tuple[int, str]]:
    pieces: list[tuple[int, str]] = []
    pattern = re.compile(r"\n\n(?:\{(?P<braced>\d+)\}|(?P<plain>\d+))\n-{10,}\n\n")
    matches = list(pattern.finditer(markdown))
    if not matches:
        return [(1, markdown.strip())] if markdown.strip() else []

    for index, match in enumerate(matches):
        raw_page = match.group("braced") or match.group("plain")
        page = int(raw_page)
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(markdown)
        pieces.append((page, markdown[start:end].strip()))
    if pieces and pieces[0][0] == 0:
        pieces = [(page + 1, text) for page, text in pieces]
    return pieces


def maybe_int(value: object) -> int | None:
    try:
        if value is None:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None
