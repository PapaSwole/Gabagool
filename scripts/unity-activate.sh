#!/usr/bin/env bash
# Activate a Unity Editor license from environment secrets only.
# Never prints secret values. Safe to run when no secrets are present:
# exits 2 and explains which variables the owner must add.
set -euo pipefail

UNITY_VERSION="${UNITY_VERSION:-6000.7.1f1}"
UNITY_EDITOR="${UNITY_EDITOR:-/opt/unity/${UNITY_VERSION}/Editor/Unity}"
if [[ ! -x "$UNITY_EDITOR" ]] && command -v unity-editor >/dev/null 2>&1; then
  UNITY_EDITOR="$(command -v unity-editor)"
fi

LOG_DIR="${UNITY_LOG_DIR:-/tmp/unity-logs}"
mkdir -p "$LOG_DIR"
ACTIVATE_LOG="${LOG_DIR}/unity-activate.log"

# Licensing client needs a writable runtime dir on headless Linux.
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp/runtime-$(id -u)}"
mkdir -p "$XDG_RUNTIME_DIR"
chmod 700 "$XDG_RUNTIME_DIR"

have() { [[ -n "${!1:-}" ]]; }

redact_log() {
  # Drop credential-bearing command lines if Unity echoes them.
  if [[ -f "$ACTIVATE_LOG" ]]; then
    grep -Eiv 'password|serial|username|@' "$ACTIVATE_LOG" | tail -n 40 || true
  fi
}

license_looks_active() {
  local log="$1"
  if grep -Eqi 'No valid Unity Editor license|Failed to activate|License is not valid|Serial number does not|Activation failed' "$log"; then
    return 1
  fi
  if grep -Eqi 'Successfully (updated license|activated)|License activated|Next license update check|LICENSE SYSTEM .* Posting' "$log"; then
    return 0
  fi
  return 1
}

write_ulf_if_provided() {
  if ! have UNITY_LICENSE; then
    return 1
  fi
  local dest_dir="${HOME}/.local/share/unity3d/Unity"
  mkdir -p "$dest_dir"
  # UNITY_LICENSE is the .ulf file contents, not a path.
  printf '%s\n' "$UNITY_LICENSE" > "${dest_dir}/Unity_lic.ulf"
  chmod 600 "${dest_dir}/Unity_lic.ulf"
  return 0
}

run_editor_activate() {
  if [[ ! -x "$UNITY_EDITOR" ]]; then
    echo "Unity Editor not found at ${UNITY_EDITOR}. Run scripts/install-unity-linux.sh first." >&2
    exit 1
  fi

  local args=(-batchmode -nographics -quit -logFile "$ACTIVATE_LOG")
  if have UNITY_EMAIL; then
    args+=(-username "$UNITY_EMAIL")
  fi
  if have UNITY_PASSWORD; then
    args+=(-password "$UNITY_PASSWORD")
  fi
  if have UNITY_SERIAL; then
    args+=(-serial "$UNITY_SERIAL")
  elif have UNITY_EMAIL && have UNITY_PASSWORD; then
    # Named-user / assigned-seat activation without a serial.
    args+=(-serial)
  fi
  if have UNITY_LICENSE; then
    local ulf="${HOME}/.local/share/unity3d/Unity/Unity_lic.ulf"
    args+=(-manualLicenseFile "$ulf")
  fi

  set +e
  "$UNITY_EDITOR" "${args[@]}"
  local status=$?
  set -e
  return "$status"
}

print_missing_secrets() {
  cat <<'EOF'
Unity license secrets are not available in this environment.

Add these as Cloud Agent environment secrets and/or GitHub Actions secrets.
Never commit them.

Unity Personal:
  UNITY_LICENSE   contents of Unity_lic.ulf from a local Hub activation
  UNITY_EMAIL     Unity account email
  UNITY_PASSWORD  Unity account password

Unity Pro / serial:
  UNITY_SERIAL    serial key (XX-XXXX-XXXX-XXXX-XXXX-XXXX)
  UNITY_EMAIL     Unity account email
  UNITY_PASSWORD  Unity account password

Optional:
  UNITY_LICENSE_SERVER  floating license server URL (Pro/Enterprise/Industry)

See Docs/UNITY_HEADLESS.md for Hub steps and where to paste the secrets.
EOF
}

main() {
  if [[ ! -x "$UNITY_EDITOR" ]]; then
    echo "Unity Editor not found at ${UNITY_EDITOR}." >&2
    exit 1
  fi

  if ! have UNITY_LICENSE && ! have UNITY_SERIAL && ! { have UNITY_EMAIL && have UNITY_PASSWORD; } && ! have UNITY_LICENSE_SERVER; then
    print_missing_secrets
    exit 2
  fi

  write_ulf_if_provided || true

  log_status=0
  run_editor_activate || log_status=$?

  if license_looks_active "$ACTIVATE_LOG"; then
    echo "Unity license activation succeeded."
    exit 0
  fi

  echo "Unity license activation did not succeed (editor exit ${log_status})." >&2
  echo "Recent activation log (credentials redacted):" >&2
  redact_log >&2
  if grep -Eqi 'No valid Unity Editor license|Failed to activate|License' "$ACTIVATE_LOG"; then
    grep -Ei 'license|activat|serial' "$ACTIVATE_LOG" | grep -Eiv 'password|username' | tail -n 20 >&2 || true
  fi
  exit 1
}

main "$@"
