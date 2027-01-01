#!/usr/bin/env bash
# Install the Linux Unity Editor that matches ProjectSettings/ProjectVersion.txt.
# Pinned to 6000.7.1f1 (changeset d6f3d73be958). Does not change the project version.
set -euo pipefail

UNITY_VERSION="6000.7.1f1"
UNITY_CHANGESET="d6f3d73be958"
UNITY_ROOT="${UNITY_ROOT:-/opt/unity/${UNITY_VERSION}}"
UNITY_EDITOR="${UNITY_ROOT}/Editor/Unity"
DOWNLOAD_DIR="${UNITY_DOWNLOAD_DIR:-/tmp/unity-dl}"
EDITOR_URL="https://download.unity3d.com/download_unity/${UNITY_CHANGESET}/LinuxEditorInstaller/Unity-${UNITY_VERSION}.tar.xz"
EDITOR_MD5="5e2f285e4d35ff33397e037beaba6289"
IL2CPP_URL="https://download.unity3d.com/download_unity/${UNITY_CHANGESET}/LinuxEditorTargetInstaller/UnitySetup-Linux-IL2CPP-Support-for-Editor-${UNITY_VERSION}.tar.xz"
IL2CPP_MD5="d4364e97cea7e351d8a819fe80951ba5"

log() { printf '[install-unity] %s\n' "$*"; }

need_cmd() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1" >&2
    exit 1
  }
}

install_apt_packages() {
  if ! command -v apt-get >/dev/null 2>&1; then
    log "apt-get not found; skipping system packages"
    return
  fi

  local sudo_cmd=()
  if [[ "$(id -u)" -ne 0 ]]; then
    sudo_cmd=(sudo)
  fi

  "${sudo_cmd[@]}" apt-get update
  # Ubuntu 24.04 renamed several GTK/audio packages with a t64 suffix.
  # Try the t64 names first, then the older names.
  local pkgs=(
    ca-certificates curl xz-utils git-lfs
    build-essential clang
    libglu1-mesa libgl1 libglib2.0-0t64
    libgtk-3-0t64 libnss3 libxss1 libxtst6
    libasound2t64 libpulse0
    libx11-xcb1 libxcomposite1 libxcursor1 libxdamage1 libxfixes3
    libxi6 libxinerama1 libxrandr2 libxrender1 libxkbcommon0 libxshmfence1
    libgbm1 libdrm2 libatk1.0-0t64 libatk-bridge2.0-0t64 libatspi2.0-0t64
    libcairo2 libpango-1.0-0 libcups2t64 libdbus-1-3
    libfontconfig1 libsm6 libice6
    xvfb fonts-liberation
  )
  if ! "${sudo_cmd[@]}" apt-get install -y --no-install-recommends "${pkgs[@]}"; then
    log "t64 package set failed; retrying with older library names"
    "${sudo_cmd[@]}" apt-get install -y --no-install-recommends \
      ca-certificates curl xz-utils git-lfs \
      build-essential clang \
      libglu1-mesa libgl1 libglib2.0-0 \
      libgtk-3-0 libnss3 libxss1 libxtst6 \
      libasound2 libpulse0 \
      xvfb fonts-liberation
  fi
}

download_and_check() {
  local url="$1"
  local dest="$2"
  local expected_md5="$3"
  mkdir -p "$(dirname "$dest")"
  if [[ -f "$dest" ]]; then
    local actual
    actual="$(md5sum "$dest" | awk '{print $1}')"
    if [[ "$actual" == "$expected_md5" ]]; then
      log "Using cached $(basename "$dest")"
      return
    fi
    log "Cached $(basename "$dest") failed checksum; re-downloading"
    rm -f "$dest"
  fi
  log "Downloading $(basename "$dest")"
  curl -fL --retry 4 --retry-delay 4 --retry-all-errors -o "$dest" "$url"
  local actual
  actual="$(md5sum "$dest" | awk '{print $1}')"
  if [[ "$actual" != "$expected_md5" ]]; then
    echo "Checksum mismatch for $dest: got $actual expected $expected_md5" >&2
    exit 1
  fi
}

already_installed() {
  [[ -x "$UNITY_EDITOR" ]] || return 1
  local reported
  reported="$("$UNITY_EDITOR" -version 2>/dev/null || true)"
  [[ "$reported" == *"$UNITY_VERSION"* ]] || return 1
  [[ -d "${UNITY_ROOT}/Editor/Data/PlaybackEngines/LinuxStandaloneSupport/Variations/linux64_player_nondevelopment_il2cpp" || -d "${UNITY_ROOT}/Editor/Data/PlaybackEngines/LinuxStandaloneSupport/Variations/linux64_player_development_il2cpp" ]] || return 1
  return 0
}

install_editor() {
  local archive="${DOWNLOAD_DIR}/Unity-${UNITY_VERSION}.tar.xz"
  download_and_check "$EDITOR_URL" "$archive" "$EDITOR_MD5"

  local sudo_cmd=()
  if [[ "$(id -u)" -ne 0 ]]; then
    sudo_cmd=(sudo)
  fi

  "${sudo_cmd[@]}" mkdir -p "$UNITY_ROOT"
  log "Extracting editor to ${UNITY_ROOT}"
  # Official Linux tarball extracts an Editor/ directory at the archive root.
  "${sudo_cmd[@]}" tar -xJf "$archive" -C "$UNITY_ROOT"
  if [[ ! -x "$UNITY_EDITOR" ]]; then
    echo "Editor binary missing after extract: $UNITY_EDITOR" >&2
    find "$UNITY_ROOT" -maxdepth 3 -type f -name Unity -o -name Unity.exe | head
    exit 1
  fi
}

install_linux_il2cpp() {
  local dest_dir="${UNITY_ROOT}/Editor/Data/PlaybackEngines/LinuxStandaloneSupport"
  if [[ -d "${dest_dir}/Variations/linux64_player_nondevelopment_il2cpp" || -d "${dest_dir}/Variations/linux64_player_development_il2cpp" ]]; then
    log "Linux IL2CPP support already present"
    return
  fi

  local archive="${DOWNLOAD_DIR}/UnitySetup-Linux-IL2CPP-Support-for-Editor-${UNITY_VERSION}.tar.xz"
  download_and_check "$IL2CPP_URL" "$archive" "$IL2CPP_MD5"

  local sudo_cmd=()
  if [[ "$(id -u)" -ne 0 ]]; then
    sudo_cmd=(sudo)
  fi

  local tmp
  tmp="$(mktemp -d)"
  tar -xJf "$archive" -C "$tmp"
  "${sudo_cmd[@]}" mkdir -p "$dest_dir"
  # Module archives unpack either the PlaybackEngines folder or its contents.
  if [[ -d "$tmp/Editor/Data/PlaybackEngines/LinuxStandaloneSupport" ]]; then
    "${sudo_cmd[@]}" cp -a "$tmp/Editor/Data/PlaybackEngines/LinuxStandaloneSupport/." "$dest_dir/"
  elif [[ -d "$tmp/LinuxStandaloneSupport" ]]; then
    "${sudo_cmd[@]}" cp -a "$tmp/LinuxStandaloneSupport/." "$dest_dir/"
  else
    "${sudo_cmd[@]}" cp -a "$tmp/." "$dest_dir/"
  fi
  rm -rf "$tmp"
  log "Installed Linux IL2CPP build support"
}

cleanup_downloads() {
  # Keep the extracted Editor; drop the multi-GB archives so CI disks stay usable.
  rm -f "${DOWNLOAD_DIR}/Unity-${UNITY_VERSION}.tar.xz" \
        "${DOWNLOAD_DIR}/UnitySetup-Linux-IL2CPP-Support-for-Editor-${UNITY_VERSION}.tar.xz"
}

link_binaries() {
  local sudo_cmd=()
  if [[ "$(id -u)" -ne 0 ]]; then
    sudo_cmd=(sudo)
  fi
  "${sudo_cmd[@]}" ln -sfn "$UNITY_EDITOR" /usr/local/bin/unity-editor
  "${sudo_cmd[@]}" chmod -R a+rX "$UNITY_ROOT"
}

main() {
  need_cmd curl
  need_cmd tar
  need_cmd md5sum

  if already_installed; then
    log "Unity ${UNITY_VERSION} already installed at ${UNITY_EDITOR}"
    link_binaries
    "$UNITY_EDITOR" -version || true
    return
  fi

  install_apt_packages
  if [[ -x "$UNITY_EDITOR" ]]; then
    log "Editor binary present; installing missing Linux modules"
  else
    install_editor
  fi
  install_linux_il2cpp
  cleanup_downloads
  link_binaries

  log "Installed Unity $("$UNITY_EDITOR" -version)"
  log "Editor path: ${UNITY_EDITOR}"
}

main "$@"
