#!/bin/bash
# Resumable driver for the #699 search: run_range.sh LO HI [OUTDIR]
# Searches LO <= n < HI with the unchanged w699_v3 (SEG = one checkpoint block = 10^6),
# writing every run's log and checkpoint lines under OUTDIR. Safe to kill at any time and
# safe to re-run with the same arguments: it asks cover_check.py which 10^6 blocks are
# missing and searches only those. It stops when cover_check reports COVERAGE_OK.
# Run it as: bash run_range.sh ... (or chmod +x). Env passed through: THREADS (default all cores), W699 (path to the binary, default ./w699_v3).
set -u; shopt -s nullglob
LO=$1; HI=$2; OUT=${3:-out_${LO}_${HI}}
HERE="$(cd "$(dirname "$0")" && pwd)"; BIN=${W699:-$HERE/w699_v3}
mkdir -p "$OUT"
for pass in 1 2 3 4 5; do
  GAPS=$(python3 -I "$HERE/cover_check.py" "$LO" "$HI" --gaps "$OUT"/cert_*.txt /dev/null)
  if [ -z "$GAPS" ]; then
    python3 -I "$HERE/cover_check.py" "$LO" "$HI" "$OUT"/cert_*.txt /dev/null | tee "$OUT/COVERAGE.txt"
    exit 0
  fi
  while read -r glo ghi; do
    ts=$(date -u +%Y%m%dT%H%M%SZ)
    echo "$(date -u) pass $pass: searching [$glo, $ghi)" >> "$OUT/driver.log"
    CERTFILE="$OUT/cert_${glo}_${ts}.txt" SEG=1000000 LOGSEC=600 "$BIN" "$glo" "$ghi" \
      > "$OUT/run_${glo}_${ts}.txt" 2> "$OUT/run_${glo}_${ts}.err"
    echo "exit=$?" >> "$OUT/run_${glo}_${ts}.txt"
  done <<< "$GAPS"
done
echo "still incomplete after 5 passes; see $OUT/driver.log" >&2; exit 1
