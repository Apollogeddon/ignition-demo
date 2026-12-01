#!/usr/bin/env bash
# Checks a deployed k3s environment (cluster/environments/k3s, 8.3) end to end,
# without Perspective, as the e2e pipeline runs it after the infra and config
# stages:
#
#   - every gateway pod is Ready, and the active Service routes to exactly one;
#   - https://<host>/StatusPing answers 200 RUNNING through the ingress, and
#     plain HTTP answers 301 to the same HTTPS URL;
#   - HTTPS sends Strict-Transport-Security, and the API refuses a request
#     without a key, its description included;
#   - the gateway API reports the database connection healthy (with the API key
#     the infra stage generated);
#   - the checks of the application itself, from each scripts/e2e-check.d/*.sh
#     (the Waterworks example's: its Assets query returns rows, its process
#     timer logs readings, and the historian has registered its tags);
#   - each backup CronJob's job completes, when run once by hand (it reaches the
#     gateway through the ingress host from inside the cluster).
#
# Each check retries until WAIT_SECONDS run out, as an 8.3 gateway restarts
# itself once after installing its API key (/StatusPing and the API answer 503
# for about 30 seconds). Exits 1 if any check fails.
#
#   HOST=ignition.10.0.0.2.nip.io GATEWAY_API_TOKEN=iac:... CA_FILE=ca.crt scripts/e2e-check.sh
#
# Settings (environment):
#   HOST               the ingress host (required)
#   GATEWAY_API_TOKEN  the gateway's API key, name:secret (required)
#   CA_FILE            CA certificate the ingress's certificate chains to; empty for the system CAs
#   NAMESPACE          the release's namespace (ignition)
#   RELEASE            the gateway's name, the chart's applicationName (ignition)
#   GATEWAYS           how many gateway pods must be Ready (2: a redundant pair)
#   CONNECTION         the gateway's database connection (demo)
#   DATABASE_POD       the database pod, whose postgres container runs the query (database-0)
#   DATABASE_URL       an external database's postgresql:// URL: count queries it with psql from here instead
#   BACKUP_CRONJOBS    CronJobs to run once and wait for ("ignition-backup database-backup"); empty for none
#   EXPECT_HSTS        whether HTTPS must send Strict-Transport-Security (true); false where hsts_max_age is 0
#   METRICS            whether the gateway module's metrics exporter must read each gateway (true)
#   WAIT_SECONDS       how long each check retries (300); INTERVAL seconds between tries (10)
#   BACKUP_WAIT_SECONDS how long a backup job may take (3 x WAIT_SECONDS, 900): a gateway's waits up to 10 minutes for its peer
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
: "${HOST:?HOST must be the gateway ingress host}"
: "${GATEWAY_API_TOKEN:?GATEWAY_API_TOKEN must be the gateway API key (name:secret)}"
NAMESPACE=${NAMESPACE:-ignition}
RELEASE=${RELEASE:-ignition}
GATEWAYS=${GATEWAYS:-2}
CONNECTION=${CONNECTION:-demo}
DATABASE_POD=${DATABASE_POD:-database-0}
BACKUP_CRONJOBS=${BACKUP_CRONJOBS-ignition-backup database-backup}
EXPECT_HSTS=${EXPECT_HSTS:-true}
METRICS=${METRICS:-true}
WAIT_SECONDS=${WAIT_SECONDS:-300}
INTERVAL=${INTERVAL:-10}
BACKUP_WAIT_SECONDS=${BACKUP_WAIT_SECONDS:-$((WAIT_SECONDS * 3))}

https=(-sS --max-time 20)
if [ -n "${CA_FILE:-}" ]; then https+=(--cacert "${CA_FILE}"); fi

failures=0
# check <description> <function>: runs the function until it succeeds or
# WAIT_SECONDS pass, then prints ok or FAIL with its last output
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

gateways_ready() {
  local pods ready
  pods=$(kubectl -n "${NAMESPACE}" get pods \
    -l "app.kubernetes.io/name=${RELEASE},app.kubernetes.io/instance=${RELEASE}" \
    -o jsonpath='{range .items[*]}{.metadata.name}={.status.conditions[?(@.type=="Ready")].status}{"\n"}{end}')
  ready=$(grep -c '=True$' <<<"${pods}" || true)
  echo "${ready}/${GATEWAYS} Ready" "$(tr '\n' ' ' <<<"${pods}")"
  [ "${ready}" -eq "${GATEWAYS}" ]
}

# active routing: the -active Service selects the Active gateway alone
active_endpoint() {
  local endpoints ready
  endpoints=$(kubectl -n "${NAMESPACE}" get endpointslices \
    -l "kubernetes.io/service-name=${RELEASE}-active" \
    -o jsonpath='{range .items[*].endpoints[*]}{.addresses[0]}={.conditions.ready}{"\n"}{end}')
  ready=$(grep -c '=true$' <<<"${endpoints}" || true)
  echo "${ready} ready endpoint(s)" "$(tr '\n' ' ' <<<"${endpoints}")"
  [ "${ready}" -eq 1 ]
}

status_ping() {
  local out code
  out=$(curl "${https[@]}" -w '\n%{http_code}' "https://${HOST}/StatusPing")
  code=${out##*$'\n'}
  echo "${code} ${out%$'\n'*}"
  [ "${code}" = 200 ] && grep -q RUNNING <<<"${out}"
}

http_redirect() {
  local out
  out=$(curl -sS --max-time 20 -o /dev/null -w '%{http_code} %{redirect_url}' "http://${HOST}/StatusPing")
  echo "${out}"
  [ "${out}" = "301 https://${HOST}/StatusPing" ]
}

# the ingress's Strict-Transport-Security: TLS ends there, so the gateway can't send it
hsts() {
  local header
  header=$(curl "${https[@]}" -D - -o /dev/null "https://${HOST}/StatusPing" | tr -d '\r' | grep -i '^strict-transport-security:' || true)
  echo "${header:-no Strict-Transport-Security header}"
  [[ "${header,,}" =~ max-age=[1-9] ]]
}

# without a key, the API refuses: an anonymous request reads nothing, not even its description
anonymous_api() {
  local code
  code=$(curl "${https[@]}" -o /dev/null -w '%{http_code}' "https://${HOST}/data/api/v1/overview")
  echo "${code}"
  [ "${code}" = 401 ] || [ "${code}" = 403 ]
}

anonymous_api_description() {
  local code
  code=$(curl "${https[@]}" -o /dev/null -w '%{http_code}' "https://${HOST}/openapi.json")
  echo "${code}"
  [ "${code}" = 401 ] || [ "${code}" = 403 ]
}

# probe <module> <gateway> <API path>: the metrics exporter's probe, asked from the first gateway's pod
# as Prometheus would ask it, through the chart's headless Service for that gateway
probe() {
  kubectl -n "${NAMESPACE}" exec "${RELEASE}-0" -c gateway -- curl -sSf --max-time 20 \
    "http://${RELEASE}-metrics:7979/probe?module=$1&target=http://${RELEASE}-$2.${NAMESPACE}.svc:8088$3"
}

# the exporter reads every gateway's redundancy state, and the database connection's health
metrics() {
  local gateway out activity summary="" ok=true
  for gateway in primary $([ "${GATEWAYS}" -gt 1 ] && echo backup); do
    out=$(probe overview "${gateway}" /data/api/v1/overview) || { summary+="${gateway} unreadable "; ok=false; continue; }
    activity=$(grep -o 'ignition_redundancy_info{[^}]*activity="[A-Za-z]*"' <<<"${out}" | sed 's/.*activity="//; s/"$//' || true)
    summary+="${gateway} ${activity:-no redundancy metric} "
    [ -n "${activity}" ] || ok=false
  done
  out=$(probe database primary /data/api/v1/resources/list/ignition/database-connection) || out=""
  if grep -q "^ignition_database_connection_healthy{connection=\"${CONNECTION}\"} 1$" <<<"${out}"; then
    summary+="${CONNECTION} healthy"
  else
    summary+="${CONNECTION} not healthy"; ok=false
  fi
  echo "${summary}"
  [ "${ok}" = true ]
}

# the API key goes in a header file, so it's never on a command line
database_connection() {
  local body
  body=$(curl "${https[@]}" -f -H @<(printf 'X-Ignition-API-Token: %s\n' "${GATEWAY_API_TOKEN}") \
    "https://${HOST}/data/api/v1/resources/find/ignition/database-connection/${CONNECTION}")
  jq -r '.healthchecks.status.result.message // "no status"' <<<"${body}"
  jq -e '.healthchecks.status.result.healthy == true' <<<"${body}" >/dev/null
}

# count <SQL that returns one count>: prints it, and succeeds when it's above zero
count() {
  local rows
  # psql over the container's socket, as the database's own user, from the
  # container's environment
  # shellcheck disable=SC2016
  if [ -n "${DATABASE_URL:-}" ]; then
    rows=$(psql -X -v ON_ERROR_STOP=1 -tA "${DATABASE_URL}" <<<"$1")
  else
    rows=$(kubectl -n "${NAMESPACE}" exec -i "${DATABASE_POD}" -c postgres -- \
      sh -c 'psql -X -v ON_ERROR_STOP=1 -tA -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<<"$1")
  fi
  rows=$(tr -d '[:space:]' <<<"${rows}")
  echo "${rows} row(s)"
  [[ "${rows}" =~ ^[0-9]+$ ]] && [ "${rows}" -gt 0 ]
}

# named_query_rows <file>: the named query's SQL returns rows, run in the database the connection uses
named_query_rows() {
  local sql
  sql=$(sed -e 's/;[[:space:]]*$//' "$1")
  count "SELECT count(*) FROM (${sql}) AS named_query;"
}

backup_job() {
  local status
  status=$(kubectl -n "${NAMESPACE}" get job "${job}" -o jsonpath='{.status.succeeded}/{.status.failed}')
  echo "succeeded/failed ${status}"
  [ "${status%%/*}" = 1 ]
}

check "the gateways are Ready" gateways_ready
check "the active Service routes to one gateway" active_endpoint
check "https://${HOST}/StatusPing answers RUNNING through the ingress" status_ping
check "plain HTTP redirects to HTTPS" http_redirect
if [ "${EXPECT_HSTS}" = true ]; then check "HTTPS sends Strict-Transport-Security" hsts; fi
check "the API refuses a request without a key" anonymous_api
check "the API's description isn't public" anonymous_api_description
check "the gateway reports the ${CONNECTION} database connection valid" database_connection
# The application's own checks: each hook calls check with the helpers above (count, named_query_rows).
# A project made with `ignite init` has none until it adds its own.
for hook in "${root}"/scripts/e2e-check.d/*.sh; do
  [ -e "${hook}" ] || continue
  # shellcheck source=/dev/null
  . "${hook}"
done
if [ "${METRICS}" = true ]; then check "the metrics exporter reads each gateway" metrics; fi
for cronjob in ${BACKUP_CRONJOBS}; do
  job="${cronjob}-e2e-$(date +%s)"
  if kubectl -n "${NAMESPACE}" create job "${job}" --from="cronjob/${cronjob}" >/dev/null; then
    WAIT_SECONDS=${BACKUP_WAIT_SECONDS} check "the ${cronjob} CronJob's job completes" backup_job
  else
    echo "FAIL the ${cronjob} CronJob's job could not be created"
    failures=$((failures + 1))
  fi
done

if [ "${failures}" -gt 0 ]; then
  echo "${failures} check(s) failed"
  exit 1
fi
echo "every check passed"
