#!/usr/bin/env bash
# Idempotent Cloud Agent install: keep the pinned Unity Editor present.
# License activation is intentionally not done here; secrets are applied at
# batch runtime by scripts/unity-activate.sh so they are never baked into a snapshot.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if command -v git-lfs >/dev/null 2>&1; then
  git lfs install --local >/dev/null 2>&1 || true
  git lfs pull || true
fi

bash "${ROOT}/scripts/install-unity-linux.sh"
bash "${ROOT}/scripts/unity-batch.sh" --check-install
