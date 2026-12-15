#!/usr/bin/env bash
# Runs Ghidra scripts headless on the analysed project.
#   tools/ghidra/gh.sh [-w] <Script.java> [args...]     -w: save changes (default is read only)
# Project: <main checkout>\work\opfg-engine-map (project "opfg", program "op-jp-update.bin").
GH='<your folder>/external\ghidra\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat'
PROJ='<your checkout>/work\opfg-engine-map'
HERE="$(cd "$(dirname "$0")" && pwd -W | tr '/' '\')"
RO='-readOnly'
if [ "$1" = "-w" ]; then RO=''; shift; fi
PROG="${OPFG_PROGRAM:-op-jp-update.bin}"
cmd //c "$GH $PROJ opfg -process $PROG -noanalysis $RO -scriptPath $HERE -postScript $*"
