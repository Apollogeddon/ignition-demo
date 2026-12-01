#!/usr/bin/env bash
# Applies database/init's SQL files, in name order, to an external PostgreSQL database: what the platform
# module and the develop stack do when they create a database, for one they don't run (the infra stage's
# external_database). Run it once, before the first deploy, as a user that can create tables:
#
#   DATABASE_URL='postgresql://ignition:<password>@db.example.com:5432/scada?sslmode=require' scripts/db-init.sh
#
# It refuses a database that already has tables in its public schema, as the files create them; FORCE=1
# runs them anyway, for a schema you've cleared yourself. Each file runs in one transaction, so a failing
# one leaves nothing of itself behind.
#
# Settings, from the environment:
#   DATABASE_URL     the database (required), as a libpq URL
#   INIT_DIR         the SQL files (database/init)
#   FORCE            1 to run on a database that already has tables
#   POSTGRES_IMAGE   the image whose psql runs when there's no psql here (docker.io/library/postgres:17.12)
set -euo pipefail

: "${DATABASE_URL:?DATABASE_URL must be the database, as postgresql://user:password@host:port/name}"
root="$(cd "$(dirname "$0")/.." && pwd)"
INIT_DIR=${INIT_DIR:-${root}/database/init}
FORCE=${FORCE:-0}
POSTGRES_IMAGE=${POSTGRES_IMAGE:-docker.io/library/postgres:17.12}

# psql here, or PostgreSQL's image through docker or podman, with the init folder mounted at /init
psql_() {
  if command -v psql >/dev/null; then
    psql -X -v ON_ERROR_STOP=1 -q "${DATABASE_URL}" "$@"
    return
  fi
  local engine
  engine=$(command -v docker || command -v podman || true)
  [ -n "${engine}" ] || { echo "db-init: needs psql, or docker or podman to run ${POSTGRES_IMAGE}" >&2; exit 2; }
  # shellcheck disable=SC2016 # expanded by the container's shell
  "${engine}" run --rm -i --network host -v "${INIT_DIR}:/init:ro" -e DATABASE_URL="${DATABASE_URL}" \
    "${POSTGRES_IMAGE}" sh -c 'psql -X -v ON_ERROR_STOP=1 -q "$DATABASE_URL" "$@"' psql "$@"
}

files=()
while IFS= read -r file; do files+=("${file}"); done < <(find "${INIT_DIR}" -maxdepth 1 -name '*.sql' | sort)
[ "${#files[@]}" -gt 0 ] || { echo "db-init: no .sql files in ${INIT_DIR}" >&2; exit 2; }

tables=$(psql_ -tA -c "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
tables=$(tr -d '[:space:]' <<<"${tables}")
if [ "${tables}" != 0 ] && [ "${FORCE}" != 1 ]; then
  echo "db-init: the database already has ${tables} table(s) in public: its schema looks applied." >&2
  echo "db-init: FORCE=1 runs the files anyway, which fails on a table they create that exists." >&2
  exit 1
fi

for file in "${files[@]}"; do
  echo "applying $(basename "${file}")"
  if command -v psql >/dev/null; then
    psql_ --single-transaction -f "${file}"
  else
    psql_ --single-transaction -f "/init/$(basename "${file}")"
  fi
done
echo "applied ${#files[@]} file(s)"
