#!/bin/sh
# A pg_dump of the database in PostgreSQL's custom format, into /backups, keeping RETENTION_DAYS of
# them; the compose stack's database-backup service runs it nightly. Restore with pg_restore.
set -eu
f="/backups/database-$(date -u +%Y%m%dT%H%M%SZ).dump"
rm -f /backups/*.dump.partial
pg_dump -Fc -f "$f.partial"
mv "$f.partial" "$f"
find /backups -name 'database-*.dump' -mtime +"${RETENTION_DAYS:-7}" -print -delete
ls -l /backups/database-*.dump
