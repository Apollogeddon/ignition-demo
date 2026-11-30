#!/bin/sh
# Apply develop/config to the develop gateway (8.3), for the compose stack's one-shot `config`
# service. The repository is mounted read-only at /repo; the state lives on the `config-state`
# volume, so a later `up` only applies what changed.
set -eu
: "${TF_VAR_gateway_url:=http://gateway:8088}"

case "${IGNITION_VERSION:-8.3}" in
  8.1*)
    echo "Ignition ${IGNITION_VERSION}: the gateway seeds its own configuration, so there's nothing to apply"
    exit 0
    ;;
esac
if [ -z "${TF_VAR_ignition_token:-}" ]; then
  echo "GATEWAY_API_TOKEN isn't set in develop/.env, so the gateway has no API key to configure it with" >&2
  exit 1
fi

# the module and its caller, refreshed from the repository on every run, beside the kept state
work=/state/develop/config
mkdir -p "${work}" /state/cluster
rm -rf /state/cluster/modules "${work}"/*.tf
cp -R /repo/cluster/modules /state/cluster/modules
cp /repo/develop/config/*.tf "${work}/"
if [ -f /repo/develop/config/.terraform.lock.hcl ]; then cp /repo/develop/config/.terraform.lock.hcl "${work}/"; fi
cd "${work}"

# On its first start with a key, the gateway restarts once to load it, and answers 503 meanwhile
echo "Waiting for the gateway's API at ${TF_VAR_gateway_url}"
tries=0
until wget -q -O /dev/null --header "X-Ignition-API-Token: ${TF_VAR_ignition_token}" \
  "${TF_VAR_gateway_url}/data/api/v1/overview" 2>/dev/null; do
  tries=$((tries + 1))
  if [ "${tries}" -ge 60 ]; then
    echo "The gateway's API didn't answer in 5 minutes: check \`docker compose logs gateway\`" >&2
    exit 1
  fi
  sleep 5
done

tofu init -input=false
tofu apply -input=false -auto-approve
echo "The develop gateway is configured"
