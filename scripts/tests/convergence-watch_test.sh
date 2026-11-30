#!/usr/bin/env bash
# Tests for convergence-watch.sh, with kubectl and the page-title probe stubbed: a rollout whose new
# Backup serves the new projects passes, one serving the old projects fails, and one never seen in the
# window is inconclusive.
set -euo pipefail
script="$(cd "$(dirname "$0")/.." && pwd)/convergence-watch.sh"
work=$(mktemp -d)
trap 'rm -rf "${work}"' EXIT
failures=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1"; else echo "FAIL $1: got $2, want $3"; failures=$((failures + 1)); fi; }

mkdir -p "${work}/bin"
# Each StatefulSet read moves the rollout on a step. STUB_STEPS lists the steps, one per line:
# "<backup revision> <backup ready> <master revision> <master ready> <title>"
cat > "${work}/bin/kubectl" <<'STUB'
#!/usr/bin/env bash
step_file="${STUB_DIR}/step"
step=$(cat "${step_file}" 2>/dev/null || echo 0)
line=$(sed -n "$((step + 1))p" <<<"${STUB_STEPS}")
[ -n "${line}" ] || line=$(tail -n 1 <<<"${STUB_STEPS}")
read -r backup_rev backup_ready master_rev master_ready title <<<"${line}"
case "$*" in
  *" get statefulset "*) echo $((step + 1)) >"${step_file}"; printf 'new' ;;
  *" get pod ignition-1 "*) printf '%s %s' "${backup_rev}" "${backup_ready}" ;;
  *" get pod ignition-0 "*) printf '%s %s' "${master_rev}" "${master_ready}" ;;
  *) echo "unexpected kubectl $*" >&2; exit 2 ;;
esac
printf '%s' "${title}" >"${STUB_DIR}/title"
STUB
cat > "${work}/bin/uv" <<'STUB'
#!/usr/bin/env bash
cat "${STUB_DIR}/title"; echo
STUB
chmod +x "${work}/bin/kubectl" "${work}/bin/uv"

# run <steps>: the watch's exit status over that rollout
run() {
  rm -f "${work}/step"
  local status=0
  STUB_STEPS=$1 STUB_DIR="${work}" PATH="${work}/bin:${PATH}" HOST=gateway.test INTERVAL=0 TIMEOUT=30 \
    "${script}" convergence-1 >"${work}/out" 2>&1 || status=$?
  echo "${status}"
}

check "the new Backup serves the new projects" "$(run "old true old true Overview
new true old true convergence-1
new true new false convergence-1
new true new true convergence-1")" 0
check "the new Backup serves the old Master's projects" "$(run "old true old true Overview
new true old true Overview
new true new false Overview
new true new true convergence-1")" 1
if grep -q "served the old projects" "${work}/out"; then echo "ok   it says which"; else echo "FAIL no message"; failures=$((failures + 1)); fi
check "no reading while the Backup was active" "$(run "old true old true Overview
new true new true convergence-1")" 2
check "an empty title isn't a reading" "$(run "new true old true x
new true new true convergence-1" | sed 's/x//')" 2

exit "${failures}"
