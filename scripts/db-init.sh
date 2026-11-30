#!/usr/bin/env bash
# Applies database/init's SQL files, in name order, to an external database: what the platform module and
# the develop stack do when they create a database, for one they don't run (the infra stage's
# external_database). Run it once, before the first deploy, as a user that can create tables:
#
#   DATABASE_URL='postgresql://ignition:<password>@db.example.com:5432/scada?sslmode=require' scripts/db-init.sh
#   DATABASE_URL='mysql://ignition:<password>@db.example.com:3306/scada' scripts/db-init.sh
#   DATABASE_URL='sqlserver://ignition:<password>@db.example.com:1433/scada?trustServerCertificate=true' scripts/db-init.sh
#
# The URL's scheme picks the engine. It refuses a database that already has tables (in PostgreSQL's public
# schema, MySQL's database or SQL Server's dbo), as the files create them; FORCE=1 runs them anyway, for a
# schema you've cleared yourself. On PostgreSQL each file runs in one transaction, so a failing one leaves
# nothing of itself behind; MySQL and SQL Server commit DDL as they go, so clear a half-applied schema
# before running it again. A MySQL or SQL Server password is passed as written: no %-escapes.
#
# Settings, from the environment:
#   DATABASE_URL      the database (required): postgresql://, mysql:// or sqlserver://user:password@host:port/name
#   INIT_DIR          the SQL files (database/init)
#   FORCE             1 to run on a database that already has tables
#   POSTGRES_IMAGE    the image whose psql runs when there's no psql here (docker.io/library/postgres:17.12)
#   MYSQL_IMAGE       the image whose mysql runs when there's no mysql here (docker.io/library/mysql:8.4)
#   SQLSERVER_IMAGE   the image whose sqlcmd runs when there's no sqlcmd here (mcr.microsoft.com/mssql/server:2022-latest)
set -euo pipefail

: "${DATABASE_URL:?DATABASE_URL must be the database, as postgresql://user:password@host:port/name}"
root="$(cd "$(dirname "$0")/.." && pwd)"
INIT_DIR=${INIT_DIR:-${root}/database/init}
FORCE=${FORCE:-0}
POSTGRES_IMAGE=${POSTGRES_IMAGE:-docker.io/library/postgres:17.12}
MYSQL_IMAGE=${MYSQL_IMAGE:-docker.io/library/mysql:8.4}
SQLSERVER_IMAGE=${SQLSERVER_IMAGE:-mcr.microsoft.com/mssql/server:2022-latest}

scheme=${DATABASE_URL%%://*}
# user:password@host:port/name?options, for the clients that don't take a URL
rest=${DATABASE_URL#*://}
userinfo=${rest%@*}
db_user=${userinfo%%:*}
db_password=${userinfo#*:}
location=${rest##*@}
hostport=${location%%/*}
db_host=${hostport%%:*}
db_port=${hostport#"${db_host}"}
db_port=${db_port#:}
db_name=${location#*/}
db_name=${db_name%%\?*}
options=""
case "${location}" in *\?*) options=${location#*\?} ;; esac

# run <client> <image> <args...>: the client here, or the image's through docker or podman, with the init
# folder mounted at /init and the args' file paths moved under it
run() {
  local client=$1 image=$2
  shift 2
  if command -v "${client##*/}" >/dev/null; then
    "${client##*/}" "$@"
    return
  fi
  local engine arg args=()
  engine=$(command -v docker || command -v podman || true)
  [ -n "${engine}" ] || { echo "db-init: needs ${client##*/}, or docker or podman to run ${image}" >&2; exit 2; }
  for arg in "$@"; do
    case "${arg}" in "${INIT_DIR}"/*) args+=("/init/${arg##*/}") ;; *) args+=("${arg}") ;; esac
  done
  # the password goes in the environment, not the arguments
  "${engine}" run --rm -i --network host -v "${INIT_DIR}:/init:ro" -e MYSQL_PWD -e SQLCMDPASSWORD --entrypoint "${client}" "${image}" "${args[@]}"
}

case "${scheme}" in
  postgresql | postgres)
    sql() { run psql "${POSTGRES_IMAGE}" -X -v ON_ERROR_STOP=1 -q "${DATABASE_URL}" -tA -c "$1"; }
    apply() { run psql "${POSTGRES_IMAGE}" -X -v ON_ERROR_STOP=1 -q "${DATABASE_URL}" --single-transaction -f "$1"; }
    count="SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'"
    ;;
  mysql | mariadb)
    export MYSQL_PWD=${db_password}
    mysql_() { run mysql "${MYSQL_IMAGE}" -h "${db_host}" -P "${db_port:-3306}" -u "${db_user}" "${db_name}" "$@"; }
    sql() { mysql_ -N -B -e "$1"; }
    apply() { mysql_ <"$1"; }
    count="SELECT count(*) FROM information_schema.tables WHERE table_schema = DATABASE()"
    ;;
  sqlserver | mssql)
    trust=()
    case ";${options//&/;};" in *";trustServerCertificate=true;"*) trust=(-C) ;; esac
    export SQLCMDPASSWORD=${db_password}
    sqlcmd_() {
      run /opt/mssql-tools18/bin/sqlcmd "${SQLSERVER_IMAGE}" -S "${db_host},${db_port:-1433}" -U "${db_user}" \
        -d "${db_name}" -b "${trust[@]}" "$@"
    }
    sql() { sqlcmd_ -h -1 -W -Q "SET NOCOUNT ON; $1"; }
    apply() { sqlcmd_ -i "$1"; }
    count="SELECT count(*) FROM information_schema.tables WHERE table_schema = 'dbo'"
    ;;
  *)
    echo "db-init: DATABASE_URL's scheme must be postgresql, mysql or sqlserver, not ${scheme}" >&2
    exit 2
    ;;
esac

files=()
while IFS= read -r file; do files+=("${file}"); done < <(find "${INIT_DIR}" -maxdepth 1 -name '*.sql' | sort)
[ "${#files[@]}" -gt 0 ] || { echo "db-init: no .sql files in ${INIT_DIR}" >&2; exit 2; }

tables=$(sql "${count}")
tables=$(tr -d '[:space:]' <<<"${tables}")
if [ "${tables}" != 0 ] && [ "${FORCE}" != 1 ]; then
  echo "db-init: the database already has ${tables} table(s): its schema looks applied." >&2
  echo "db-init: FORCE=1 runs the files anyway, which fails on a table they create that exists." >&2
  exit 1
fi

for file in "${files[@]}"; do
  echo "applying $(basename "${file}")"
  apply "${file}"
done
echo "applied ${#files[@]} file(s)"
