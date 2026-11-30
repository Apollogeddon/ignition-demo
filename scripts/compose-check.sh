#!/usr/bin/env bash
# Checks a running production compose stack (compose/docker-compose.yml) as a user would, through
# Caddy: the gateway answers RUNNING over HTTPS with a certificate that verifies, HTTP redirects to
# HTTPS, HTTPS sends HSTS, the API refuses a request without a key, the config service applied the
# gateway's configuration and its database connection is valid (8.3), and each backup job runs.
#
#   COMPOSE="docker compose -f compose/docker-compose.yml" scripts/compose-check.sh
#
# Settings, from the environment (the stack's compose/.env names most of them):
#   COMPOSE            the compose command for the stack (required), with its -f, -p and --env-file
#   GATEWAY_HOSTNAME   the stack's host name (required)
#   GATEWAY_API_TOKEN  its API key, name:secret (required on 8.3)
#   IGNITION_VERSION   8.1 or 8.3 (8.3): 8.1 has no API or gateway backup to check
#   HTTP_PORT, HTTPS_PORT   the ports Caddy publishes (80, 443), reached on 127.0.0.1
#   CA_FILE            the CA the certificate chains to; default: Caddy's own, copied from its container
#   CONNECTION         the gateway's database connection (demo)
#   BACKUPS            the backup services to run once ("backup database-backup"); empty for none
#   WAIT_SECONDS       how long each check retries (600); INTERVAL seconds between tries (10)
# Exits 1 if any check fails.
set -euo pipefail

: "${COMPOSE:?COMPOSE must be the compose command for the stack}"
: "${GATEWAY_HOSTNAME:?GATEWAY_HOSTNAME must be the host name of the stack}"
IGNITION_VERSION=${IGNITION_VERSION:-8.3}
HTTP_PORT=${HTTP_PORT:-80}
HTTPS_PORT=${HTTPS_PORT:-443}
CONNECTION=${CONNECTION:-demo}
BACKUPS=${BACKUPS-backup database-backup}
WAIT_SECONDS=${WAIT_SECONDS:-600}
INTERVAL=${INTERVAL:-10}
read -r -a compose <<<"${COMPOSE}"

work=$(mktemp -d)
trap 'rm -rf "${work}"' EXIT
if [ -z "${CA_FILE:-}" ]; then
  CA_FILE="${work}/ca.crt"
  # Caddy's own CA (TLS=internal); a Let's Encrypt certificate needs CA_FILE=/etc/ssl/certs/ca-certificates.crt
  "${compose[@]}" cp proxy:/data/caddy/pki/authorities/local/root.crt "${CA_FILE}" >/dev/null 2>&1 || true
fi
base="https://${GATEWAY_HOSTNAME}:${HTTPS_PORT}"
https=(-sS --max-time 20 --cacert "${CA_FILE}" --resolve "${GATEWAY_HOSTNAME}:${HTTPS_PORT}:127.0.0.1")

failures=0
check() {
  local deadline=$((SECONDS + WAIT_SECONDS)) out
  while true; do
    if out=$("$2" 2>&1); then
      echo "ok   $1${out:+: ${out}}"
      return 0
    fi
    if [ "${SECONDS}" -ge "${deadline}" ]; then
      echo "FAIL $1${out:+: ${out}}"
      failures=$((failures + 1))
      return 0
    fi
    sleep "${INTERVAL}"
  done
}

status_ping() { curl "${https[@]}" "${base}/StatusPing" | grep -o '"state":"RUNNING"'; }
http_redirect() {
  local out
  out=$(curl -sS --max-time 20 -o /dev/null -w '%{http_code} %{redirect_url}' \
    --resolve "${GATEWAY_HOSTNAME}:${HTTP_PORT}:127.0.0.1" "http://${GATEWAY_HOSTNAME}:${HTTP_PORT}/StatusPing")
  echo "${out}"
  [[ "${out}" =~ ^30[178]\ https:// ]]
}
hsts() { curl "${https[@]}" -o /dev/null -D - "${base}/StatusPing" | grep -i '^strict-transport-security:' | tr -d '\r'; }
anonymous_api() {
  local code
  code=$(curl "${https[@]}" -o /dev/null -w '%{http_code}' "${base}/data/api/v1/overview")
  echo "${code}"
  [ "${code}" = 401 ] || [ "${code}" = 403 ]
}
config_applied() {
  local state
  state=$("${compose[@]}" ps -a config --format '{{.State}} {{.ExitCode}}')
  echo "${state}"
  [ "${state}" = "exited 0" ]
}
database_connection() {
  local body
  body=$(curl "${https[@]}" -f -H @<(printf 'X-Ignition-API-Token: %s\n' "${GATEWAY_API_TOKEN}") \
    "${base}/data/api/v1/resources/find/ignition/database-connection/${CONNECTION}")
  jq -r '.healthchecks.status.result.message // "no status"' <<<"${body}"
  jq -e '.healthchecks.status.result.healthy == true' <<<"${body}" >/dev/null
}
backup_runs() { "${compose[@]}" exec -T "${service}" "/backup/${script}.sh" | tail -n 1; }

check "the gateway answers RUNNING over HTTPS, with a certificate that verifies" status_ping
check "plain HTTP redirects to HTTPS" http_redirect
check "HTTPS sends Strict-Transport-Security" hsts
if [ "${IGNITION_VERSION}" != 8.1 ]; then
  : "${GATEWAY_API_TOKEN:?GATEWAY_API_TOKEN must be the API key of the gateway}"
  check "the API refuses a request without a key" anonymous_api
  check "the config service applied the gateway's configuration" config_applied
  check "the gateway reports the ${CONNECTION} database connection valid" database_connection
fi
for service in ${BACKUPS}; do
  script=gateway
  [ "${service}" = database-backup ] && script=database
  if [ "${service}" = backup ] && [ "${IGNITION_VERSION}" = 8.1 ]; then continue; fi
  WAIT_SECONDS=0 check "the ${service} service's backup runs" backup_runs
done

[ "${failures}" -eq 0 ] || { echo "${failures} check(s) failed"; exit 1; }
echo "all checks passed"
