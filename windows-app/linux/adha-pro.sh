#!/bin/sh
set -eu
ROOT=/usr/lib/adha-pro
export PATH="${ROOT}/packages/platform-tools:${HOME}/.adha/tools/platform-tools:${PATH}"
export LD_LIBRARY_PATH="${ROOT}/python/lib${LD_LIBRARY_PATH:+:${LD_LIBRARY_PATH}}"
export TCL_LIBRARY="${ROOT}/python/lib/tcl8.6"
export TK_LIBRARY="${ROOT}/python/lib/tk8.6"
export PYTHONPATH="${ROOT}${PYTHONPATH:+:${PYTHONPATH}}"
export PYTHONNOUSERSITE=1
cd "$ROOT"
exec "$ROOT/python/bin/python3" -m adha_pro "$@"
