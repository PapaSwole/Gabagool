#!/usr/bin/env bash
# Run the Gabagool Unity project in batchmode.
# Usage:
#   scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.OpenProjectAndCheckCompile
#   scripts/unity-batch.sh --tests EditMode
#   scripts/unity-batch.sh --activate-only
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UNITY_VERSION="${UNITY_VERSION:-6000.7.1f1}"
UNITY_EDITOR="${UNITY_EDITOR:-/opt/unity/${UNITY_VERSION}/Editor/Unity}"
if [[ ! -x "$UNITY_EDITOR" ]] && command -v unity-editor >/dev/null 2>&1; then
  UNITY_EDITOR="$(command -v unity-editor)"
fi

LOG_DIR="${UNITY_LOG_DIR:-${ROOT}/Logs}"
mkdir -p "$LOG_DIR"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp/runtime-$(id -u)}"
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

usage() {
  cat <<'EOF'
Usage:
  scripts/unity-batch.sh <ExecuteMethod>
  scripts/unity-batch.sh --tests EditMode|PlayMode|EditMode,PlayMode
  scripts/unity-batch.sh --activate-only
  scripts/unity-batch.sh --check-install

Examples:
  scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.OpenProjectAndCheckCompile
  scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.ValidateAll
  scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.BuildBlock01
  scripts/unity-batch.sh Gabagool.EditorTools.CiTasks.BakeFremontNavMesh
EOF
}

if [[ $# -lt 1 ]]; then
  usage
  exit 1
fi

if [[ ! -x "$UNITY_EDITOR" ]]; then
  echo "Unity Editor ${UNITY_VERSION} is not installed. Run scripts/install-unity-linux.sh" >&2
  exit 1
fi

if [[ "$1" == "--check-install" ]]; then
  echo "Unity editor: $UNITY_EDITOR"
  "$UNITY_EDITOR" -version
  if [[ -d "/opt/unity/${UNITY_VERSION}/Editor/Data/PlaybackEngines/LinuxStandaloneSupport" ]]; then
    echo "Linux standalone support: present"
  else
    echo "Linux standalone support: missing" >&2
    exit 1
  fi
  exit 0
fi

if [[ "$1" == "--activate-only" ]]; then
  exec "${ROOT}/scripts/unity-activate.sh"
fi

# Activate when secrets exist. If they do not, continue so the Editor can
# report the license error instead of hiding it.
if [[ -n "${UNITY_LICENSE:-}${UNITY_SERIAL:-}${UNITY_EMAIL:-}${UNITY_PASSWORD:-}${UNITY_LICENSE_SERVER:-}" ]]; then
  "${ROOT}/scripts/unity-activate.sh"
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG_FILE="${LOG_DIR}/unity-batch-${STAMP}.log"
TEST_RESULTS=""

editor_args=(
  -batchmode
  -nographics
  -projectPath "$ROOT"
  -logFile "$LOG_FILE"
  -accept-apiupdate
)

if [[ "$1" == "--tests" ]]; then
  platform="${2:-EditMode}"
  results="${LOG_DIR}/test-results-${platform//,/-}-${STAMP}.xml"
  editor_args+=(
    -runTests
    -testPlatform "$platform"
    -testResults "$results"
  )
  TEST_RESULTS="$results"
else
  editor_args+=(
    -executeMethod "$1"
    -quit
  )
fi

echo "Running Unity ${UNITY_VERSION} batchmode; log: ${LOG_FILE}"
set +e
"$UNITY_EDITOR" "${editor_args[@]}"
status=$?
set -e

if [[ -f "$LOG_FILE" ]]; then
  # Surface the useful tail without dumping the whole import log.
  tail -n 80 "$LOG_FILE" || true
fi

if grep -Eqi 'No valid Unity Editor license found|Failed to activate license|License is not valid' "$LOG_FILE" 2>/dev/null; then
  echo "Unity Editor started but reported a license error. Add UNITY_LICENSE / UNITY_EMAIL / UNITY_PASSWORD (Personal) or UNITY_SERIAL / UNITY_EMAIL / UNITY_PASSWORD (Pro). See Docs/UNITY_HEADLESS.md." >&2
  exit 3
fi

if grep -Eq 'Scripts have compiler errors|error CS[0-9]+' "$LOG_FILE" 2>/dev/null; then
  echo "Unity reported compile errors. See ${LOG_FILE}" >&2
  exit 1
fi

if [[ "$1" == "--tests" ]]; then
  if [[ -f "${TEST_RESULTS:-}" ]] && grep -q 'failed="[1-9]' "$TEST_RESULTS"; then
    echo "Unity tests failed. Results: ${TEST_RESULTS}" >&2
    exit 1
  fi
fi

exit "$status"
