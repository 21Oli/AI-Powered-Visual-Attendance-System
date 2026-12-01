#!/usr/bin/env bash
# P7.4.14-R — checkpoint-owned temporary PostgreSQL cluster helper.
#
# The cluster is brand new (created by this checkpoint with initdb) and lives
# entirely in the system temp folder. It is never an existing project
# database, never the Compose `db-data` volume, and never the unknown local
# 5432 instance.
set -u

PGBIN="/c/Program Files/PostgreSQL/18/bin"
ROOT="${TEMP:-/tmp}/p7414r"
# Git Bash reports TEMP as a Windows path; normalise to /c/... form.
case "$ROOT" in
  [A-Za-z]:*) ROOT="/$(echo "${ROOT:0:1}" | tr 'A-Z' 'a-z')${ROOT:2}" ;;
esac
ROOT="${ROOT//\\//}"
DATA="$ROOT/pgdata"
LOGF="$ROOT/logs/postgres.log"
PORT=55433

ready() {
  "$PGBIN/pg_isready.exe" -h 127.0.0.1 -p "$PORT" >/dev/null 2>&1
}

case "${1:-status}" in
  start)
    if ready; then echo "already_ready"; exit 0; fi
    # Detach through cmd.exe's `start` so the postmaster is not a child of
    # this shell (a killed shell must not take the cluster with it).
    cmd //c start "" /b "$(cygpath -w "$PGBIN/pg_ctl.exe")" \
      -D "$(cygpath -w "$DATA")" -l "$(cygpath -w "$LOGF")" \
      -o "-p $PORT -c listen_addresses=127.0.0.1 -c max_connections=50" \
      start >/dev/null 2>&1
    for _ in $(seq 1 40); do
      if ready; then echo "started"; exit 0; fi
      sleep 0.5
    done
    echo "start_failed"; tail -15 "$LOGF" 2>/dev/null; exit 1
    ;;
  stop)
    if ! ready; then echo "not_running"; exit 0; fi
    "$PGBIN/pg_ctl.exe" -D "$DATA" -m immediate stop >/dev/null 2>&1
    for _ in $(seq 1 40); do
      if ! ready; then echo "stopped"; exit 0; fi
      sleep 0.5
    done
    echo "stop_failed"; exit 1
    ;;
  status)
    if ready; then echo "ready"; else echo "not_ready"; fi
    ;;
  *)
    echo "usage: $0 {start|stop|status}" >&2; exit 2 ;;
esac
