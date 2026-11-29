#!/usr/bin/env bash
# Restores the newest gateway backup into a fresh gateway and checks it came back
# whole, as the e2e pipeline runs it once the backup CronJob has run:
#
#   1. copies the newest .gwbk off the backup volume, through a short-lived pod;
#   2. starts the gateway image in a container on this machine with Ignition's
#      own restore (-r), and waits for it to report RUNNING;
#   3. checks every configuration resource the running gateway has in its core
#      collection (database connections, historians, journals, user sources,
#      identity providers, profiles) exists on the restored one.
#
# A backup that has never been restored isn't known to work: this is the
# restore, done on every e2e run instead of during an outage.
#
# The external collection isn't compared: it holds what the environment supplies
# rather than what the gateway owns (gateway/api-token.sh's key and its security
# level, the image's icon libraries), and a backup leaves it out by design. The
# local collection is each gateway's own (its redundancy role), so isn't either.
#
# Runs where kubectl reaches the cluster and docker (or podman) can run the image.
# Settings, from the environment:
#   IMAGE           the gateway image to restore into (required): the one deployed
#   NAMESPACE       the release's namespace ("ignition")
#   RELEASE         the release's name ("ignition"): the backup volume is
#                   <release>-backup, the gateway pod <release>-0
#   CONTAINER       the gateway's container in that pod ("gateway")
#   WAIT_SECONDS    how long the restored gateway has to reach RUNNING (600)
#   KEEP            a folder to keep the restored backup in; empty for none
set -euo pipefail

IMAGE=${IMAGE:?set IMAGE to the gateway image to restore into}
NAMESPACE=${NAMESPACE:-ignition}
RELEASE=${RELEASE:-ignition}
CONTAINER=${CONTAINER:-gateway}
WAIT_SECONDS=${WAIT_SECONDS:-600}
KEEP=${KEEP:-}
engine=${CONTAINER_ENGINE:-$(command -v docker >/dev/null && echo docker || echo podman)}
resources=/usr/local/bin/ignition/data/config/resources
reader="${RELEASE}-restore-drill"
restored="${RELEASE}-restore-drill-$$"

work=$(mktemp -d)
cleanup() {
  kubectl -n "${NAMESPACE}" delete pod "${reader}" --ignore-not-found --wait=false >/dev/null 2>&1 || true
  "${engine}" rm -f "${restored}" >/dev/null 2>&1 || true
  rm -rf "${work}"
}
trap cleanup EXIT

# core resources, one per line, as <module>/<type>/<name>, from find's resource.json paths
core_resources() { sed -n "s|^${resources}/core/\(.*\)/resource.json$|\1|p" | sort; }

# 1. The newest backup, read through a pod that mounts the volume read-only, with the
# backup CronJob's own image and the restricted Pod Security the namespace enforces
echo "Reading the newest backup from ${RELEASE}-backup"
# a reader left by an earlier run, still terminating, would block the name
kubectl -n "${NAMESPACE}" delete pod "${reader}" --ignore-not-found --wait=true >/dev/null
image=$(kubectl -n "${NAMESPACE}" get cronjob "${RELEASE}-backup" \
  -o jsonpath='{.spec.jobTemplate.spec.template.spec.containers[0].image}')
kubectl -n "${NAMESPACE}" run "${reader}" --image="${image}" --restart=Never \
  --labels="app.kubernetes.io/name=${reader}" --overrides="$(cat <<JSON
{
  "spec": {
    "automountServiceAccountToken": false,
    "securityContext": {"runAsUser": 65532, "runAsGroup": 65532, "runAsNonRoot": true,
                        "seccompProfile": {"type": "RuntimeDefault"}},
    "containers": [{
      "name": "reader",
      "image": "${image}",
      "command": ["sleep", "900"],
      "securityContext": {"allowPrivilegeEscalation": false, "runAsNonRoot": true,
                          "readOnlyRootFilesystem": true, "capabilities": {"drop": ["ALL"]}},
      "resources": {"requests": {"cpu": "10m", "memory": "16Mi"}, "limits": {"cpu": "200m", "memory": "64Mi"}},
      "volumeMounts": [{"name": "backups", "mountPath": "/backups", "readOnly": true}]
    }],
    "volumes": [{"name": "backups", "persistentVolumeClaim": {"claimName": "${RELEASE}-backup", "readOnly": true}}]
  }
}
JSON
)" >/dev/null
kubectl -n "${NAMESPACE}" wait --for=condition=Ready "pod/${reader}" --timeout=180s >/dev/null
# shellcheck disable=SC2016 # expanded in the pod
newest=$(kubectl -n "${NAMESPACE}" exec "${reader}" -- sh -c 'ls -1t /backups/*.gwbk 2>/dev/null | head -n 1')
if [ -z "${newest}" ]; then
  echo "FAIL there's no .gwbk on ${RELEASE}-backup: run the backup CronJob first" >&2
  exit 1
fi
size=$(kubectl -n "${NAMESPACE}" exec "${reader}" -- stat -c %s "${newest}")
kubectl -n "${NAMESPACE}" exec "${reader}" -- cat "${newest}" > "${work}/backup.gwbk"
if [ "$(stat -c %s "${work}/backup.gwbk")" != "${size}" ]; then
  echo "FAIL the copy of ${newest} is $(stat -c %s "${work}/backup.gwbk") bytes, not ${size}" >&2
  exit 1
fi
echo "ok   ${newest} (${size} bytes)"
if [ -n "${KEEP}" ]; then mkdir -p "${KEEP}" && cp "${work}/backup.gwbk" "${KEEP}/"; fi

# What the running gateway has
kubectl -n "${NAMESPACE}" exec "${RELEASE}-0" -c "${CONTAINER}" -- find "${resources}/core" -name resource.json \
  | core_resources > "${work}/live"
echo "ok   ${RELEASE}-0 has $(wc -l < "${work}/live") core resources"

# 2. A fresh gateway from the same image, restored from it. The EULA is accepted for
# this throwaway container, as the image's smoke test does.
chmod a+r "${work}/backup.gwbk"
"${engine}" run -d --name "${restored}" \
  -e ACCEPT_IGNITION_EULA=Y -e DISABLE_QUICKSTART=true -e IGNITION_EDITION=standard \
  -v "${work}/backup.gwbk:/restore/backup.gwbk:ro" \
  "${IMAGE}" -n restore-drill -m 1024 -r /restore/backup.gwbk -- \
  -Dignition.projects.dir=/usr/local/bin/ignition/assets/projects >/dev/null
deadline=$(( $(date +%s) + WAIT_SECONDS ))
# captured, then matched: with pipefail, grep -q stopping early would fail the pipe
until [[ "$("${engine}" exec "${restored}" curl -s -m 5 http://localhost:8088/StatusPing 2>/dev/null)" == *RUNNING* ]]; do
  if [ "$(date +%s)" -ge "${deadline}" ]; then
    "${engine}" logs --tail 60 "${restored}" >&2
    echo "FAIL the restored gateway isn't RUNNING after ${WAIT_SECONDS}s" >&2
    exit 1
  fi
  sleep 5
done
if [[ "$("${engine}" logs "${restored}" 2>&1)" != *"Restoring system due to user initiated restore"* ]]; then
  "${engine}" logs --tail 60 "${restored}" >&2
  echo "FAIL the gateway started, but its log doesn't show the restore" >&2
  exit 1
fi
echo "ok   the restored gateway is RUNNING"

# 3. Every core resource came back. A built-in a gateway recreates on start (a driver,
# a default tag group) is in neither the backup nor the gap: it's recreated here too.
"${engine}" exec "${restored}" find "${resources}/core" -name resource.json | core_resources > "${work}/restored"
missing=$(comm -23 "${work}/live" "${work}/restored")
if [ -n "${missing}" ]; then
  echo "FAIL the restored gateway is missing $(wc -l <<< "${missing}") core resource(s):" >&2
  while IFS= read -r resource; do echo "       ${resource}" >&2; done <<< "${missing}"
  exit 1
fi
echo "ok   all $(wc -l < "${work}/live") core resources restored"
