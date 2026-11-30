#!/usr/bin/env bash
# Watches a redundant pair's rolling upgrade and records which projects the active gateway serves while
# the pair runs two images, for the e2e pipeline's convergence check.
#
# The StatefulSet replaces the Backup (<release>-1) first and then the Master (<release>-0), so while the
# Master restarts on the new image, the new Backup is the active gateway and the ingress routes to it. The
# new image's projects carry a marker in the "/" page's title; if redundancy sync had copied the old
# Master's projects to the new Backup, the page would show the old title instead.
#
#   scripts/convergence-watch.sh <marker>      run alongside the upgrade's apply; exits once it's done
#
# Settings, from the environment: HOST (the ingress host), NAMESPACE and RELEASE ("ignition"), and
# TIMEOUT in seconds (1800) and INTERVAL between readings (5). Exits 1 if the Backup was seen serving the old projects, 0 if it served the
# new ones, and 2 if the rollout ended without a reading while the Backup was active.
set -euo pipefail

marker=${1:?give the marker in the new projects page title}
namespace=${NAMESPACE:-ignition}
release=${RELEASE:-ignition}
deadline=$((SECONDS + ${TIMEOUT:-1800}))
root=$(cd "$(dirname "$0")/.." && pwd)

title() {
  uv run --no-project --with playwright==1.65.2 "${root}/scripts/page_title.py" \
    "https://${HOST:?}/data/perspective/client/project/" --ignore-https-errors --timeout 20 2>/dev/null || true
}
pod() { # pod <ordinal>: "<revision> <ready>" of one gateway pod, or "none"
  kubectl -n "${namespace}" get pod "${release}-$1" \
    -o jsonpath='{.metadata.labels.controller-revision-hash} {.status.containerStatuses[0].ready}' 2>/dev/null || echo none
}

seen_new=0
seen_old=0
while [ "${SECONDS}" -lt "${deadline}" ]; do
  update=$(kubectl -n "${namespace}" get statefulset "${release}" -o jsonpath='{.status.updateRevision}' 2>/dev/null || true)
  read -r backup_rev backup_ready _ <<<"$(pod 1)"
  read -r master_rev master_ready _ <<<"$(pod 0)"
  if [ -n "${update}" ] && [ "${backup_rev}" = "${update}" ] && [ "${backup_ready}" = true ]; then
    if [ "${master_rev}" != "${update}" ] || [ "${master_ready}" != true ]; then
      # the window: the new Backup is up, and the Master is old or restarting
      t=$(title)
      echo "$(date -u +%T) backup on the new image, master ${master_rev:-gone}/${master_ready:-down}: title '${t}'"
      case "${t}" in
        *"${marker}"*) seen_new=$((seen_new + 1)) ;;
        "") ;;
        *) seen_old=$((seen_old + 1)) ;;
      esac
    else
      t=$(title)
      echo "$(date -u +%T) both on the new image: title '${t}'"
      break
    fi
  fi
  sleep "${INTERVAL:-5}"
done

if [ "${seen_old}" -gt 0 ]; then
  echo "::error::the new Backup served the old projects ${seen_old} time(s) while the Master restarted: redundancy sync overrides the image"
  exit 1
fi
if [ "${seen_new}" -gt 0 ]; then
  echo "The new Backup served the new projects (${seen_new} reading(s)) while the Master restarted"
  exit 0
fi
echo "::warning::no reading while the Backup was active on the new image: the check was inconclusive"
exit 2
