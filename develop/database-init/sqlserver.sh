#!/usr/bin/env bash
# The develop stack's database-init service, for SQL Server: create the demo database, and a demo login
# that owns it, then run database/init's files in name order while the database has no tables. SQL
# Server, unlike PostgreSQL and MySQL, runs no init scripts of its own. Each step checks first, so a run
# that failed part way finishes on the next (docker compose up database-init). The repository is
# mounted read-only at /repo.
set -euo pipefail
sqlcmd() { /opt/mssql-tools18/bin/sqlcmd -C -S database -U sa -P "${MSSQL_SA_PASSWORD}" -b "$@"; }
count() { sqlcmd -h -1 -W -Q "SET NOCOUNT ON; $1" "${@:2}"; }

[ "$(count "SELECT count(*) FROM sys.databases WHERE name = 'demo'")" != 0 ] || sqlcmd -Q "CREATE DATABASE demo"
# the login takes develop/.env's DB_PASSWORD, as sa does; the policy check is off for it, as SQL Server
# refuses a password that contains the login's name (this is the develop stack's own database only)
if [ "$(count "SELECT count(*) FROM sys.server_principals WHERE name = 'demo'")" = 0 ]; then
  sqlcmd -v password="${MSSQL_SA_PASSWORD}" \
    -Q "CREATE LOGIN demo WITH PASSWORD = '\$(password)', DEFAULT_DATABASE = demo, CHECK_POLICY = OFF"
fi
if [ "$(count "SELECT count(*) FROM sys.database_principals WHERE name = 'demo'" -d demo)" = 0 ]; then
  sqlcmd -d demo -Q "CREATE USER demo FOR LOGIN demo; ALTER ROLE db_owner ADD MEMBER demo"
fi
if [ "$(count "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'dbo'" -d demo)" != 0 ]; then
  echo "The demo database has tables: database/init isn't run again"
  exit 0
fi
for file in /repo/database/init/*.sql; do
  [ -e "${file}" ] || continue
  echo "applying $(basename "${file}")"
  sqlcmd -d demo -i "${file}"
done
echo "The demo database is ready"
