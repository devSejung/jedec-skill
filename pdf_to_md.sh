cat > /home/eon/work/jesd_skill/run_all_jedec_convert.sh <<'BASH'
#!/usr/bin/env bash
set -euo pipefail

ROOT="/home/eon/work/jesd_skill"
DOCS_DIR="$ROOT/docs"
REPORTS_DIR="$ROOT/reports"

mkdir -p "$DOCS_DIR" "$REPORTS_DIR"

run_convert() {
  local pdf="$1"
  local doc="$2"
  local generation="$3"
  local revision="$4"
  local outdir="$5"
  local report="$6"

  rm -rf "$outdir"

  TORCH_DEVICE=cpu python -m jedec_convert convert \
    --input "$pdf" \
    --doc "$doc" \
    --generation "$generation" \
    --revision "$revision" \
    --backend marker \
    --output "$outdir"

  python -m jedec_convert validate \
    --input "$outdir" \
    --report "$report"
}

run_convert \
  "$ROOT/JESD209-4E.pdf" \
  "JESD209-4E" \
  "LPDDR4" \
  "E" \
  "$DOCS_DIR/lpddr4" \
  "$REPORTS_DIR/lpddr4_conversion_report.md"

run_convert \
  "$ROOT/JESD209-5C.pdf" \
  "JESD209-5C" \
  "LPDDR5" \
  "C" \
  "$DOCS_DIR/lpddr5" \
  "$REPORTS_DIR/lpddr5_conversion_report.md"

run_convert \
  "$ROOT/JESD209-6.pdf" \
  "JESD209-6" \
  "LPDDR6" \
  "" \
  "$DOCS_DIR/lpddr6" \
  "$REPORTS_DIR/lpddr6_conversion_report.md"

echo "done"
BASH

chmod +x /home/eon/work/jesd_skill/run_all_jedec_convert.sh