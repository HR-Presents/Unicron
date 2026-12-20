#!/usr/bin/env bash

set -euo pipefail
umask 077

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MANIFESTS="$ROOT/release/manifests"
SCRIPTS="$ROOT/release/scripts"
CONFIG="$HOME/.config/unicron"

cd "$ROOT"

fail() {
    echo "[ERROR] $*" >&2
    exit 1
}

preflight() {
    bash "$SCRIPTS/preflight.sh"
}

configure() {
    mkdir -p "$CONFIG"
    chmod 700 "$CONFIG"

    python3.14 - "$CONFIG" <<'PY'
from pathlib import Path
import secrets
import os
import sys

root = Path(sys.argv[1])
key = root / "rag.key"

if not key.exists():
    fd = os.open(
        key,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o600
    )

    with os.fdopen(fd, "w") as stream:
        stream.write(secrets.token_hex(32) + "\n")

    print("[PASS] Secure API key generated")
else:
    print("[PASS] Existing API key preserved")

if not key.is_file() or not key.stat().st_size:
    raise SystemExit("Invalid API key")

key.chmod(0o600)
PY
}

verify() {
    echo "===== ENVIRONMENT VALIDATION ====="

    test -x "$ROOT/.venv/bin/python" ||
        fail "Backend environment missing"

    test -x "$ROOT/.venv312/bin/python" ||
        fail "Inference environment missing"

    "$ROOT/.venv/bin/python" -m pip check
    "$ROOT/.venv312/bin/python" -m pip check

    "$ROOT/.venv/bin/python" - <<'PY'
import torch

assert torch.__version__ == "2.15.0+cu132"
assert torch.version.cuda == "13.2"

print("[PASS] Backend CUDA build")
PY

    "$ROOT/.venv312/bin/python" - <<'PY'
import torch
import vllm

assert torch.__version__ == "2.14.0+cu130"
assert torch.version.cuda == "13.0"
assert torch.cuda.is_available()
assert vllm.__version__ == "0.35.0"

print("[PASS] Inference CUDA build")
PY

    echo "===== MODEL INTEGRITY ====="

    HF_HUB_OFFLINE=1 \
    "$ROOT/.venv/bin/python" \
    "$SCRIPTS/provision_models.py" --verify-only

    echo "===== SOURCE VALIDATION ====="

    "$ROOT/.venv/bin/python" -m compileall -q \
        "$ROOT/backend/app/universal_rag"

    bash -n "$ROOT/unicron"

    node --check \
        "$ROOT/frontend/server/unicron-production.mjs"

    test -s "$CONFIG/rag.key" ||
        fail "API key missing"

    test -x "$ROOT/frontend/node_modules/.bin/vite" ||
        fail "Frontend dependencies missing"

    echo "[PASS] Installation verification completed"
}

install() {
    preflight

    if [[ ! -x "$ROOT/.venv/bin/python" ||
          ! -x "$ROOT/.venv312/bin/python" ||
          -f "$ROOT/.venv/.unicron-installing" ||
          -f "$ROOT/.venv312/.unicron-installing" ]]; then

        test -x "$SCRIPTS/install_dependencies.sh" ||
            fail "Dependency provisioning not configured"

        bash "$SCRIPTS/install_dependencies.sh"
    else
        echo "[PASS] Existing Python environments preserved"
    fi

    configure

    echo "===== MODEL PROVISIONING ====="

    env -u HF_HUB_OFFLINE -u TRANSFORMERS_OFFLINE \
    "$ROOT/.venv/bin/python" \
    "$SCRIPTS/provision_models.py"

    echo "===== FRONTEND PROVISIONING ====="

    if [[ ! -x "$ROOT/frontend/node_modules/.bin/vite" ]]; then
        (
            cd "$ROOT/frontend"
            npm ci
        )
    else
        echo "[PASS] Existing frontend dependencies preserved"
    fi

    verify

    echo
    echo "UNICRON installation verified."
    echo "Start: ./unicron start"
    echo "Open:  ./unicron open"
}

case "${1:---check}" in
    --check)
        preflight
        ;;
    --verify)
        verify
        ;;
    --install)
        install
        ;;
    --help|-h)
        echo "UNICRON Installer"
        echo "  --check    Check prerequisites"
        echo "  --verify   Verify existing installation"
        echo "  --install  Provision installation"
        ;;
    *)
        fail "Unknown command. Use --help"
        ;;
esac
