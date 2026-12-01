#!/bin/sh
# A gateway backup (.gwbk) through the 8.3 API, into /backups, keeping RETENTION_DAYS of them; the
# compose stack's backup service runs it nightly. Written under a temporary name and renamed once
# complete, so a failed run never leaves a truncated backup to restore. 8.1 has no backup API: back
# up its data volume instead (compose/README.md).
set -eu
case "${IGNITION_VERSION:-8.3}" in
  8.1*) echo "Ignition 8.1 has no backup API: nothing to do"; exit 0 ;;
esac
f="/backups/gateway-$(date -u +%Y%m%dT%H%M%SZ).gwbk"
rm -f /backups/*.partial
# a gateway in the middle of a restart answers 503 for a while: try for ten minutes
tries=0
until wget -q -T 900 -O "$f.partial" --header "X-Ignition-API-Token: ${GATEWAY_API_TOKEN}" \
  "${GATEWAY_URL}/data/api/v1/backup"; do
  rm -f "$f.partial"
  tries=$((tries + 1))
  [ "$tries" -lt 40 ] || { echo "the gateway didn't give a backup in ten minutes" >&2; exit 1; }
  sleep 15
done
[ -s "$f.partial" ] || { echo "the gateway's backup was empty" >&2; rm -f "$f.partial"; exit 1; }
mv "$f.partial" "$f"
find /backups -name 'gateway-*.gwbk' -mtime +"${RETENTION_DAYS:-7}" -print -delete
ls -l /backups/gateway-*.gwbk
