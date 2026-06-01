#!/usr/bin/env bash
set -euo pipefail

ROOT="/home/eon/work/jesd_skill"
DOCS_DIR="$ROOT/docs"
REPORTS_DIR="$ROOT/reports"
HEARTBEAT_SECONDS=600

mkdir -p "$DOCS_DIR" "$REPORTS_DIR"

timestamp() {
  date '+%Y-%m-%d %H:%M:%S'
}

progress_snapshot() {
  local outdir="$1"
  local files=0
  local size="0"
  if [[ -d "$outdir" ]]; then
    files=$(find "$outdir" -type f | wc -l)
    size=$(du -sh "$outdir" 2>/dev/null | awk '{print $1}')
  fi
  printf '[%s] heartbeat outdir=%s files=%s size=%s\n' "$(timestamp)" "$outdir" "$files" "$size"
}

run_with_heartbeat() {
  local outdir="$1"
  shift

  "$@" &
  local cmd_pid=$!

  while kill -0 "$cmd_pid" 2>/dev/null; do
    sleep "$HEARTBEAT_SECONDS" &
    local sleep_pid=$!
    wait "$sleep_pid" || true
    if kill -0 "$cmd_pid" 2>/dev/null; then
      progress_snapshot "$outdir"
    fi
  done

  wait "$cmd_pid"
}

run_convert() {
  local pdf="$1"
  local doc="$2"
  local generation="$3"
  local revision="$4"
  local outdir="$5"
  local report="$6"

  printf '[%s] start convert doc=%s generation=%s output=%s\n' "$(timestamp)" "$doc" "$generation" "$outdir"
  rm -rf "$outdir"

  run_with_heartbeat "$outdir" env TORCH_DEVICE=cpu python -m jedec_convert convert \
    --input "$pdf" \
    --doc "$doc" \
    --generation "$generation" \
    --revision "$revision" \
    --backend marker \
    --output "$outdir"

  progress_snapshot "$outdir"
  printf '[%s] start validate doc=%s report=%s\n' "$(timestamp)" "$doc" "$report"
  python -m jedec_convert validate \
    --input "$outdir" \
    --report "$report"
  printf '[%s] finished doc=%s\n' "$(timestamp)" "$doc"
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

printf '[%s] done\n' "$(timestamp)"
