#!/bin/bash
# Backend container startup hook.
#
# The application entrypoint is Python's tools/run_api.py. This script exists
# only to provide a stable, auditable CMD wrapper and to surface platform
# notes explicitly; it does not change the application's startup contract.
#
# Notes:
#  - The local runner's single-process guard is Windows-specific (msvcrt).
#    In a Linux container the guard is not available by design, so the
#    container relies on the rest of the startup gate (settings validation
#    and the G2/G8 schema compatibility check) plus deployment discipline to
#    avoid two serving processes on the same dataset.
#  - Migrations are never applied here automatically. Run tools/run_migrations.py
#    from an operator-controlled step first if needed.
set -euo pipefail

exec python tools/run_api.py "$@"
