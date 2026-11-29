#!/usr/bin/env bash
# check() evals each condition later, so the single quotes are deliberate
# shellcheck disable=SC2016
# Tests for restore-drill.sh, with kubectl and docker stubbed: a complete restore
# passes, and each way a restore goes wrong fails with its own message.
set -euo pipefail
script="$(cd "$(dirname "$0")/.." && pwd)/restore-drill.sh"
work=$(mktemp -d)
trap 'rm -rf "${work}"' EXIT
failures=0
check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; failures=$((failures + 1)); fi; }

resources=/usr/local/bin/ignition/data/config/resources
# paths <resource>...: find's output for those core resources
paths() { for r in "$@"; do echo "${resources}/core/${r}/resource.json"; done; }

mkdir -p "${work}/bin"
cat > "${work}/bin/kubectl" <<'STUB'
#!/usr/bin/env bash
case "$*" in
  *" delete pod "*|*" run "*|*" wait "*) ;;
  *" get cronjob "*) printf 'curlimages/curl:8' ;;
  *" exec "*" sh -c "*) printf '%s\n' "${STUB_NEWEST}" ;;
  *" exec "*" stat "*) printf '%s\n' "${STUB_SIZE}" ;;
  *" exec "*" cat "*) printf '%s' "${STUB_CONTENT}" ;;
  *" exec "*" find "*) printf '%b' "${STUB_LIVE}" ;;
  *) echo "unexpected kubectl $*" >&2; exit 2 ;;
esac
STUB
cat > "${work}/bin/docker" <<'STUB'
#!/usr/bin/env bash
case "$*" in
  "run "*|"rm "*) ;;
  "exec "*" curl "*) printf '%s' "${STUB_PING}" ;;
  "exec "*" find "*) printf '%b' "${STUB_RESTORED}" ;;
  "logs "*) printf '%s\n' "${STUB_LOGS}" ;;
  *) echo "unexpected docker $*" >&2; exit 2 ;;
esac
STUB
chmod +x "${work}/bin/kubectl" "${work}/bin/docker"

live=$(paths ignition/database-connection/demo com.inductiveautomation.historian/historian-provider/demo ignition/user-source/demo)
# drill [VAR=value...]: runs the drill against a healthy restore, with any stub overridden
drill() {
  env PATH="${work}/bin:${PATH}" CONTAINER_ENGINE=docker IMAGE=gateway:test WAIT_SECONDS=0 \
    STUB_NEWEST=/backups/gateway-20260101T000000Z.gwbk STUB_CONTENT=gwbk STUB_SIZE=4 \
    STUB_LIVE="${live}\n" STUB_RESTORED="${live}\n$(paths ignition/database-driver/SQLite)\n" \
    STUB_PING='{"state":"RUNNING"}' STUB_LOGS='I [IgnitionGateway] Restoring system due to user initiated restore...' \
    "$@" "${script}" > "${work}/out" 2>&1
}

check "a complete restore passes" 'drill && grep -q "all 3 core resources restored" "${work}/out"'
check "a resource missing from the restore fails, naming it" \
  'STUB_RESTORED=$(paths ignition/database-connection/demo ignition/user-source/demo); ! drill STUB_RESTORED="${STUB_RESTORED}" &&
   grep -q "missing 1 core resource" "${work}/out" && grep -q "historian-provider/demo" "${work}/out"'
check "no backup on the volume fails" '! drill STUB_NEWEST= && grep -q "no .gwbk" "${work}/out"'
check "a short copy fails" '! drill STUB_SIZE=5 && grep -q "not 5" "${work}/out"'
check "a gateway that never runs fails" '! drill STUB_PING="{\"state\":\"STARTING\"}" && grep -q "isn'"'"'t RUNNING" "${work}/out"'
check "a gateway that started without restoring fails" '! drill STUB_LOGS=started && grep -q "doesn'"'"'t show the restore" "${work}/out"'
check "IMAGE is required" '! env -u IMAGE PATH="${work}/bin:${PATH}" "${script}" > "${work}/out" 2>&1 && grep -q "set IMAGE" "${work}/out"'

[ "${failures}" -eq 0 ] || { echo "${failures} check(s) failed"; exit 1; }
