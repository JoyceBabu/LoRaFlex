#!/usr/bin/env bash
# Validate the corrected project. Never exports fabrication files.
set -euo pipefail
cd "$(dirname "$0")"
PYTHON=${PYTHON:-python3}
CLI=${KICAD_CLI:-kicad-cli}
if ! command -v "$CLI" >/dev/null 2>&1; then
  if [ -x /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli ]; then
    CLI=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
  else
    echo 'KiCad CLI unavailable; install KiCad or set KICAD_CLI.' >&2
    exit 127
  fi
fi
mkdir -p kicad_checks
"$PYTHON" firmware/validate_pinmap.py
"$PYTHON" firmware/validate_source.py
"$PYTHON" firmware/test_pump_model.py
"$CLI" version || true
status=0
"$CLI" sch erc --severity-all --exit-code-violations --output kicad_checks/erc.rpt LoRaFlex.kicad_sch || status=1
# KiCad 10 supports native automatic zone refill/save. Older CLI versions
# must use the PCB editor's B command once; no manual copper corrections.
help_text=$("$CLI" pcb drc --help 2>&1)
refill=()
if [[ "$help_text" == *--refill-zones* && "$help_text" == *--save-board* ]]; then
  [ -e kicad_checks/board-before-first-refill.kicad_pcb ] || cp LoRaFlex.kicad_pcb kicad_checks/board-before-first-refill.kicad_pcb
  refill=(--refill-zones --save-board)
else
  if ! "$PYTHON" -c 'import sys;sys.path.insert(0,"firmware");from kicad_reader import load_sexpr,items;z=items(load_sexpr("LoRaFlex.kicad_pcb"),"zone");sys.exit(0 if len(z)==2 and all(items(q,"filled_polygon") for q in z) else 1)'; then
    echo 'This KiCad version lacks CLI refill/save. Open LoRaFlex.kicad_pro, open PCB, press B once, save, close the editor and rerun. No pad/via/footprint edits needed.' >&2
    exit 2
  fi
fi
"$CLI" pcb drc ${refill[@]+"${refill[@]}"} --schematic-parity --severity-all --exit-code-violations --output kicad_checks/drc.rpt LoRaFlex.kicad_pcb || status=1
if ! "$PYTHON" -c 'import sys;sys.path.insert(0,"firmware");from kicad_reader import load_sexpr,items;z=items(load_sexpr("LoRaFlex.kicad_pcb"),"zone");sys.exit(0 if len(z)==2 and all(items(q,"filled_polygon") for q in z) else 1)'; then
  echo 'Both filled copper zones were not found in the saved board. Do not fabricate.' >&2
  status=1
fi
if [ "$status" -ne 0 ]; then
  echo 'Checks failed or reported violations; inspect kicad_checks. No fabrication export.' >&2
else
  echo 'Native checks returned success; physical footprints, power, RF, actual pump safety and Gerber review remain separate release gates.'
fi
exit "$status"
