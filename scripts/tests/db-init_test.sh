#!/usr/bin/env bash
# Tests for db-init.sh, with psql stubbed: every init file is applied in name order, each in a single
# transaction; a database that already has tables is refused unless FORCE=1; and DATABASE_URL is required.
set -euo pipefail
script="$(cd "$(dirname "$0")/.." && pwd)/db-init.sh"
work=$(mktemp -d)
trap 'rm -rf "${work}"' EXIT
failures=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: got $2, want $3"; failures=$((failures + 1)); fi; }

mkdir -p "${work}/bin" "${work}/init"
echo "CREATE TABLE b ();" >"${work}/init/02-seed.sql"
echo "CREATE TABLE a ();" >"${work}/init/01-schema.sql"
echo "not sql" >"${work}/init/README.md"
# psql: answers the table count with STUB_TABLES, and records each file it's given
cat > "${work}/bin/psql" <<'STUB'
#!/usr/bin/env bash
case "$*" in
  *information_schema.tables*) echo "${STUB_TABLES}" ;;
  *--single-transaction*-f*) echo "${@: -1}" >>"${STUB_DIR}/applied" ;;
  *) echo "unexpected psql $*" >&2; exit 2 ;;
esac
STUB
chmod +x "${work}/bin/psql"

# run <tables> [env...]: the script's exit status against a database with that many tables
run() {
  rm -f "${work}/applied"
  local status=0 tables=$1
  shift
  env STUB_TABLES="${tables}" STUB_DIR="${work}" PATH="${work}/bin:${PATH}" INIT_DIR="${work}/init" \
    DATABASE_URL=postgresql://u:p@db.test/x "$@" "${script}" >"${work}/out" 2>&1 || status=$?
  echo "${status}"
}

check "an empty database gets every file" "$(run 0)" 0
check "in name order" "$(xargs -n1 basename <"${work}/applied" | paste -sd ' ')" "01-schema.sql 02-seed.sql"
check "a database with tables is refused" "$(run 3)" 1
check "and nothing is applied" "$([ -e "${work}/applied" ] && echo applied || echo none)" none
check "FORCE=1 applies anyway" "$(run 3 FORCE=1)" 0
rc=0; env -u DATABASE_URL PATH="${work}/bin:${PATH}" "${script}" >/dev/null 2>&1 || rc=$?
check "DATABASE_URL is required" "$([ "${rc}" -ne 0 ] && echo refused || echo ran)" refused

exit "${failures}"
