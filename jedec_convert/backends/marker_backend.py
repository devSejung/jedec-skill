from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import json
from pathlib import Path

import pypdfium2 as pdfium

from ..models import ConversionArtifacts, ConvertedPage, ConvertRequest
from ..utils import parse_page_marker_block
from .base import ConversionBackend


class MarkerBackend(ConversionBackend):
    name = "marker"
    pages_per_chunk = 32

    def convert(self, request: ConvertRequest) -> ConversionArtifacts:
        executable = shutil.which("marker_single")
        if executable is None:
            raise RuntimeError(
                "Marker backend is not installed. Install it with `pip install marker-pdf` "
                "and ensure `marker_single` is on PATH."
            )

        with tempfile.TemporaryDirectory(prefix="jedec_marker_") as temp_dir_str:
            temp_dir = Path(temp_dir_str)
            env = os.environ.copy()
            total_pages = len(pdfium.PdfDocument(str(request.input_pdf)))
            chunk_ranges = self._chunk_ranges(total_pages)

            markdown_parts: list[str] = []
            copied_images: list[Path] = []
            image_map: dict[str, str] = {}
            source_markdowns: list[str] = []
            runs: list[dict[str, object]] = []

            final_images = request.output_dir / "images"
            final_images.mkdir(parents=True, exist_ok=True)

            for chunk_index, (start_page, end_page) in enumerate(chunk_ranges, start=1):
                chunk_dir = temp_dir / f"chunk_{chunk_index:03d}"
                chunk_dir.mkdir(parents=True, exist_ok=True)
                config_path = chunk_dir / "marker_config.json"
                config_path.write_text(
                    json.dumps(
                        {
                            "paginate_output": True,
                            "page_separator": "-" * 48,
                            "disable_ocr": True,
                        }
                    ),
                    encoding="utf-8",
                )
                cmd = [
                    executable,
                    str(request.input_pdf),
                    "--page_range",
                    f"{start_page}-{end_page}",
                    "--output_dir",
                    str(chunk_dir),
                    "--output_format",
                    "markdown",
                    "--config_json",
                    str(config_path),
                    "--disable_tqdm",
                    "--disable_multiprocessing",
                ]

                proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
                if proc.returncode != 0:
                    message = proc.stderr.strip() or proc.stdout.strip() or "unknown marker failure"
                    raise RuntimeError(
                        f"Marker conversion failed for pages {start_page + 1}-{end_page + 1}: {message}"
                    )

                markdown_path = self._find_markdown_output(chunk_dir)
                markdown_parts.append(markdown_path.read_text(encoding="utf-8").strip())
                source_markdowns.append(str(markdown_path))
                chunk_images, chunk_image_map = self._copy_images(chunk_dir, final_images)
                copied_images.extend(chunk_images)
                image_map.update(chunk_image_map)
                runs.append(
                    {
                        "page_range": [start_page + 1, end_page + 1],
                        "command": cmd,
                        "stdout": proc.stdout.strip(),
                        "stderr": proc.stderr.strip(),
                        "source_markdown": str(markdown_path),
                    }
                )

            markdown = "\n\n".join(part for part in markdown_parts if part).strip() + "\n"
            for original, rewritten in image_map.items():
                markdown = markdown.replace(f"({original})", f"({rewritten})")
                markdown = markdown.replace(f"({Path(original).name})", f"({rewritten})")
            page_chunks = [
                ConvertedPage(page_number=page_number, text=text)
                for page_number, text in parse_page_marker_block(markdown)
            ]

            return ConversionArtifacts(
                markdown=markdown,
                pages=page_chunks,
                image_paths=copied_images,
                image_map=image_map,
                backend_metadata={
                    "backend": self.name,
                    "total_pages": total_pages,
                    "pages_per_chunk": self.pages_per_chunk,
                    "runs": runs,
                    "source_markdowns": source_markdowns,
                },
            )

    def _chunk_ranges(self, total_pages: int) -> list[tuple[int, int]]:
        ranges: list[tuple[int, int]] = []
        for start in range(0, total_pages, self.pages_per_chunk):
            end = min(start + self.pages_per_chunk - 1, total_pages - 1)
            ranges.append((start, end))
        return ranges

    def _find_markdown_output(self, root: Path) -> Path:
        candidates = sorted(root.rglob("*.md")) + sorted(root.rglob("*.markdown"))
        if not candidates:
            raise RuntimeError("Marker did not produce a markdown file.")
        candidates.sort(key=lambda item: (len(item.parts), item.name))
        return candidates[0]

    def _copy_images(self, source_root: Path, target_dir: Path) -> tuple[list[Path], dict[str, str]]:
        copied: list[Path] = []
        image_map: dict[str, str] = {}
        for path in sorted(source_root.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
                continue
            destination = target_dir / path.name
            if destination.exists() and destination.read_bytes() == path.read_bytes():
                copied.append(destination)
                image_map[str(path.relative_to(source_root)).replace("\\", "/")] = f"images/{destination.name}"
                continue
            if destination.exists():
                stem = destination.stem
                suffix = destination.suffix
                index = 2
                while destination.exists():
                    destination = target_dir / f"{stem}_{index}{suffix}"
                    index += 1
            shutil.copy2(path, destination)
            copied.append(destination)
            image_map[str(path.relative_to(source_root)).replace("\\", "/")] = f"images/{destination.name}"
        return copied, image_map
