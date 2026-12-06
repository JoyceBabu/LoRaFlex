#!/usr/bin/env bash
# Validate the project without modifying it. Never exports fabrication files.
#
# Every check runs against one temporary snapshot of the working tree, so all
# reports describe the same files. Each run writes to its own directory under
# kicad_checks/ (or $VALIDATE_OUT). kicad_checks/LATEST.txt names the most
# recent run and its result; it is invalidated before any other step, so a
# failed setup, missing tool or interrupted run never leaves an earlier PASS
# looking current.
set -uo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3}
CLI=${KICAD_CLI:-kicad-cli}
export PYTHONDONTWRITEBYTECODE=1

base=${VALIDATE_OUT:-kicad_checks}
mkdir -p "$base" || { echo "Cannot create $base. Validation NOT run." >&2; exit 2; }
started=$(date -u +%Y-%m-%dT%H:%M:%SZ)
run="$base/run-$(date -u +%Y%m%dT%H%M%SZ)-$$"
latest="$base/LATEST.txt"
# Reports written by earlier versions of this script directly under kicad_checks/.
rm -f "$base"/erc.rpt "$base"/drc.rpt "$base"/host.log "$base"/zone_fill.log "$base"/summary.txt
printf 'IN PROGRESS: %s started %s. No result yet; not evidence.\n' "$run" "$started" > "$latest"

if ! command -v "$CLI" >/dev/null 2>&1; then
  if [ -z "${KICAD_CLI:-}" ] && [ -x /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli ]; then
    CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
  else
    printf 'NOT RUN: KiCad CLI unavailable (%s). No current validation result.\n' "$started" > "$latest"
    echo 'KiCad CLI unavailable; install KiCad or set KICAD_CLI. Native validation NOT run.' >&2
    exit 127
  fi
fi

mkdir -p "$run"
summary="$run/summary.txt"
results=()
finished=0
status=0
head=$(git rev-parse --short HEAD 2>/dev/null || echo unknown)
dirty=$(git status --porcelain --untracked-files=no 2>/dev/null | tr '\n' ';')
dirty=${dirty:-none}
kicad_version=$("$CLI" version 2>/dev/null | tail -1)
snap_hash=pending
work=

finish() {
  local verdict word
  if [ "$finished" -ne 1 ]; then
    word=INCOMPLETE; verdict='INCOMPLETE - run interrupted or setup failed; these reports are not evidence.'
  elif [ "$status" -ne 0 ]; then
    word=FAIL; verdict='FAIL - inspect the reports in this directory. No fabrication export.'
  else
    word=PASS; verdict='PASS for the checks listed above only. Physical fit, power, RF, pump safety and Gerber inspection remain separate release gates.'
  fi
  {
    echo "LoRaFlex validation run"
    echo "Run directory:  $run"
    echo "Started (UTC):  $started"
    echo "Finished (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)"
    echo "Git HEAD:       $head"
    echo "Tracked changes vs HEAD: $dirty"
    echo "Snapshot SHA-256 (CAD, libraries, pin map, BOM, firmware): $snap_hash"
    echo "KiCad CLI:      $kicad_version"
    echo "Python:         $("$PYTHON" --version 2>&1)"
    echo
    for r in ${results[@]+"${results[@]}"}; do echo "$r"; done
    echo
    echo "RESULT: $verdict"
  } > "$summary"
  printf '%s: %s (HEAD %s, snapshot %s)\n' "$word" "$run" "$head" "$snap_hash" > "$latest"
  [ -n "$work" ] && rm -rf "$work"
}
trap finish EXIT
trap 'exit 130' INT TERM HUP

work=$(mktemp -d "${VALIDATE_TMPDIR:-${TMPDIR:-/tmp}}/loraflex-validate.XXXXXX") || {
  echo 'Cannot create a temporary snapshot directory; set VALIDATE_TMPDIR. Validation NOT run.' >&2
  work=; exit 2
}
snap="$work/snapshot"
mkdir -p "$snap"
cp -R LoRaFlex.kicad_pcb LoRaFlex.kicad_sch LoRaFlex.kicad_pro LoRaFlex.kicad_dru \
  LoRaFlex.kicad_sym LoRaFlex.pretty fp-lib-table sym-lib-table PIN_MAP.csv BOM.csv \
  firmware "$snap"/ || { echo 'Snapshot copy failed. Validation NOT run.' >&2; exit 2; }
rm -rf "$snap/firmware/__pycache__"
snap_hash=$(cd "$snap" && find . -type f | LC_ALL=C sort | xargs shasum -a 256 | shasum -a 256 | cut -d' ' -f1)

record() {  # record NAME EXIT_CODE
  if [ "$2" -eq 0 ]; then results+=("PASS  $1"); else results+=("FAIL  $1"); status=1; fi
}

# Host checks: file consistency and reference/unit tests, not manufacturer verification.
for t in validate_pinmap.py validate_source.py test_pump_model.py test_zone_fill_check.py; do
  (cd "$snap/firmware" && "$PYTHON" "$t") >> "$run/host.log" 2>&1
  record "host: $t" $?
done

# Native checks on the snapshot exactly as it would be fabricated.
"$CLI" sch erc --severity-all --exit-code-violations --output "$run/erc.rpt" "$snap/LoRaFlex.kicad_sch" >> "$run/native.log" 2>&1
record 'native: ERC (all severities)' $?
"$CLI" pcb drc --schematic-parity --severity-all --exit-code-violations --output "$run/drc.rpt" "$snap/LoRaFlex.kicad_pcb" >> "$run/native.log" 2>&1
record 'native: DRC with schematic parity (all severities)' $?

# Copper fill freshness: refill and save a second copy, then compare. Any
# nonzero refill/save exit, or a board file that was not rewritten, fails.
help_text=$("$CLI" pcb drc --help 2>&1)
if [[ "$help_text" == *--refill-zones* && "$help_text" == *--save-board* ]]; then
  refill="$work/refill"
  cp -R "$snap" "$refill"
  stamp="$work/before-refill"
  touch "$stamp"
  sleep 1  # make the rewritten board's modification time unambiguous
  "$CLI" pcb drc --refill-zones --save-board --output "$run/drc-refill.rpt" "$refill/LoRaFlex.kicad_pcb" > "$run/zone_fill.log" 2>&1
  rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "Zone refill/save exited with status $rc." >> "$run/zone_fill.log"
    record 'native: zone refill and save of temporary copy' 1
  elif [ ! "$refill/LoRaFlex.kicad_pcb" -nt "$stamp" ]; then
    echo 'Zone refill reported success but did not rewrite the board file.' >> "$run/zone_fill.log"
    record 'native: zone refill and save of temporary copy' 1
  else
    (cd "$snap/firmware" && "$PYTHON" zone_fill_check.py "$snap/LoRaFlex.kicad_pcb" "$refill/LoRaFlex.kicad_pcb") >> "$run/zone_fill.log" 2>&1
    record 'native: copper fill matches a fresh refill' $?
  fi
else
  echo 'This KiCad CLI cannot refill zones: copper fill freshness UNVERIFIED.' >> "$run/zone_fill.log"
  results+=('FAIL  native: copper fill freshness UNVERIFIED (CLI lacks --refill-zones/--save-board); release-blocking')
  status=1
fi

finished=1
grep -E '^(PASS|FAIL|WARN)' "$run/zone_fill.log" 2>/dev/null || true
for r in "${results[@]}"; do echo "$r"; done
if [ "$status" -ne 0 ]; then
  echo "Checks failed; see $run/. No fabrication export." >&2
else
  echo "All listed checks passed; see $summary. Physical, power, RF, pump-safety and Gerber gates remain."
fi
exit "$status"
